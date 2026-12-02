import { Request, Response } from 'express'
import mongoose from 'mongoose'
import * as bookcarsTypes from ':bookcars-types'
import * as bookcarsHelper from ':bookcars-helper'
import Booking from '../models/Booking'
import Car from '../models/Car'
import Driver from '../models/Driver'
import User from '../models/User'
import Setting from '../models/Setting'
import Notification from '../models/Notification'
import NotificationCounter from '../models/NotificationCounter'
import * as env from '../config/env.config'
import * as logger from '../utils/logger'
import * as mailHelper from '../utils/mailHelper'
import i18n from '../lang/i18n'

const { DispatchStatus, DriverAction, CharterServiceType } = bookcarsTypes

/**
 * Allowed state transitions of the trip lifecycle.
 * Each action maps the expected current status to the next one.
 */
const transitions: Record<string, { from: bookcarsTypes.DispatchStatus[], to: bookcarsTypes.DispatchStatus }> = {
  [DriverAction.Accept]: { from: [DispatchStatus.Dispatched], to: DispatchStatus.Accepted },
  [DriverAction.Arrive]: { from: [DispatchStatus.Accepted], to: DispatchStatus.Arrived },
  [DriverAction.Start]: { from: [DispatchStatus.Arrived], to: DispatchStatus.InTrip },
  [DriverAction.Complete]: { from: [DispatchStatus.InTrip], to: DispatchStatus.Completed },
  [DriverAction.Cancel]: {
    from: [DispatchStatus.Requested, DispatchStatus.Dispatched, DispatchStatus.Accepted, DispatchStatus.Arrived],
    to: DispatchStatus.Cancelled,
  },
}

/**
 * Make sure the booking has a dispatch object and return it.
 */
const ensureDispatch = (booking: env.Booking): bookcarsTypes.DispatchInfo => {
  if (!booking.dispatch) {
    booking.dispatch = {
      status: DispatchStatus.Requested,
      events: [],
    } as bookcarsTypes.DispatchInfo
  }
  return booking.dispatch
}

/**
 * Whether the session user can manage the given booking as staff.
 */
const canManage = (sessionUser: env.User, booking: env.Booking) => {
  if (sessionUser.type === bookcarsTypes.UserType.Admin) {
    return true
  }
  if (sessionUser.type === bookcarsTypes.UserType.Supplier) {
    return booking.supplier?.toString() === sessionUser._id.toString()
  }
  return false
}

const canDrive = (sessionUser: env.User, dispatch?: bookcarsTypes.DispatchInfo) => {
  const driver = dispatch?.driver
  const driverId = typeof driver === 'object' && driver ? driver._id : driver
  return !!driverId && driverId.toString() === sessionUser._id.toString()
}

/**
 * Create an in-app notification (and bump the unread counter) for a user.
 * Mail is intentionally not sent here so the dispatch flow never depends on
 * an SMTP server; the existing notification centre shows it immediately.
 */
const notifyUser = async (userId: string | mongoose.Types.ObjectId, bookingId: string, message: string) => {
  try {
    const uid = new mongoose.Types.ObjectId(String(userId))
    await Notification.create({ user: uid, message, booking: bookingId })
    await NotificationCounter.updateOne({ user: uid }, { $inc: { count: 1 } }, { upsert: true })

    // Send the mail without blocking the dispatch flow. A missing or
    // unreachable SMTP server must never fail the trip operation.
    const user = await User.findById(uid)
    if (user?.email && user.enableEmailNotifications) {
      mailHelper
        .sendMail({
          from: env.SMTP_FROM,
          to: user.email,
          subject: message,
          html: `<p>${message}</p>`,
        })
        .catch((mailErr) => logger.error('[dispatch.notifyUser] mail', mailErr))
    }
  } catch (err) {
    logger.error('[dispatch.notifyUser]', err)
  }
}

/**
 * Assign a driver to a booking (dispatch it).
 *
 * @export
 * @async
 * @param {Request} req
 * @param {Response} res
 */
export const assign = async (req: Request, res: Response) => {
  try {
    const { bookingId, driverId } = req.body as bookcarsTypes.AssignDispatchPayload

    if (!bookingId || !driverId) {
      res.status(400).send('bookingId and driverId are required')
      return
    }

    const sessionUser = await User.findById(req.user?._id)
    if (!sessionUser) {
      res.sendStatus(401)
      return
    }

    const booking = await Booking.findById(bookingId)
    if (!booking) {
      res.status(404).send('Booking not found')
      return
    }

    if (!canManage(sessionUser, booking)) {
      res.status(403).send('Forbidden')
      return
    }

    const driver = await User.findById(driverId)
    if (
      !driver
      || driver.blacklisted
      || ![bookcarsTypes.UserType.Driver, bookcarsTypes.UserType.User].includes(driver.type as bookcarsTypes.UserType)
    ) {
      res.status(400).send('Invalid driver')
      return
    }

    const dispatch = ensureDispatch(booking)
    if (env.ENABLE_APPROVAL && !dispatch.approved) {
      res.status(400).send('Trip not approved')
      return
    }

    //
    // A driver profile is required for a chauffeured charter: the profile
    // holds the vehicle ranges, the cities and the languages the driver can
    // serve. A driver without a profile cannot be dispatched.
    //
    const profile = await Driver.findOne({ user: driver._id }).lean()
    if (!profile) {
      res.status(400).send('The driver has no driver profile')
      return
    }
    if (profile.status === bookcarsTypes.DriverStatus.OffDuty) {
      res.status(400).send('The driver is off duty')
      return
    }

    const car = await Car.findById(booking.car).lean()
    if (profile.vehicleRanges?.length && car?.range && !profile.vehicleRanges.includes(car.range)) {
      res.status(400).send('The driver does not serve this vehicle range')
      return
    }

    // Prevent the same car or driver from being dispatched to overlapping trips.
    const conflict = await Booking.findOne({
      _id: { $ne: booking._id },
      $or: [{ car: booking.car }, { 'dispatch.driver': driver._id.toString() }],
      'dispatch.status': {
        $in: [DispatchStatus.Dispatched, DispatchStatus.Accepted, DispatchStatus.Arrived, DispatchStatus.InTrip],
      },
      from: { $lt: booking.to },
      to: { $gt: booking.from },
    }).select('_id')
    if (conflict) {
      res.status(409).send('Vehicle or driver already assigned in this period')
      return
    }

    dispatch.driver = driver._id as unknown as string
    dispatch.status = DispatchStatus.Dispatched
    dispatch.events.push({
      status: DispatchStatus.Dispatched,
      at: new Date(),
      operator: sessionUser.fullName,
    })

    await booking.save()

    await notifyUser(driver._id, bookingId, `${sessionUser.fullName} has assigned you a trip.`)
    res.status(200).send(booking.dispatch)
  } catch (err) {
    logger.error(`[dispatch.assign] ${i18n.t('ERROR')} ${JSON.stringify(req.body)}`, err)
    res.status(400).send(i18n.t('ERROR') + err)
  }
}

/**
 * List the trips visible to the session user (driver sees own trips, staff
 * sees all or the trips of their supplier).
 *
 * @export
 * @async
 * @param {Request} req
 * @param {Response} res
 */
export const getTrips = async (req: Request, res: Response) => {
  try {
    const sessionUser = await User.findById(req.user?._id)
    if (!sessionUser) {
      res.sendStatus(401)
      return
    }

    const page = Math.max(Number.parseInt(String(req.params.page || '1'), 10) || 1, 1)
    const size = Math.min(Math.max(Number.parseInt(String(req.params.size || '20'), 10) || 20, 1), 100)

    const filter: Record<string, unknown> = { 'dispatch.status': { $exists: true } }

    if (sessionUser.type === bookcarsTypes.UserType.Driver) {
      filter['dispatch.driver'] = sessionUser._id
    } else if (sessionUser.type === bookcarsTypes.UserType.Supplier) {
      filter.supplier = sessionUser._id
    } else if (sessionUser.type !== bookcarsTypes.UserType.Admin) {
      // A regular user may be both a requester and an assigned driver
      filter.$or = [
        { 'dispatch.driver': sessionUser._id },
        { 'dispatch.requester': sessionUser._id },
      ]
    }

    const [rows, rowCount] = await Promise.all([
      Booking.find(filter)
        .sort({ 'dispatch.events.at': -1, _id: 1 })
        .skip((page - 1) * size)
        .limit(size)
        .populate('car', 'name licensePlate image')
        .populate('dispatch.driver', 'fullName phone')
        .populate('dispatch.requester', 'fullName phone')
        .lean(),
      Booking.countDocuments(filter),
    ])

    res.json({
      rows,
      page,
      size,
      rowCount,
      pageCount: Math.ceil(rowCount / size),
    })
  } catch (err) {
    logger.error(`[dispatch.getTrips] ${i18n.t('ERROR')}`, err)
    res.status(400).send(i18n.t('ERROR') + err)
  }
}

/**
 * Advance the trip through its lifecycle (accept, arrive, start, complete,
 * cancel) and record the event with the optional position and odometer.
 *
 * @export
 * @async
 * @param {Request} req
 * @param {Response} res
 */
export const action = async (req: Request, res: Response) => {
  try {
    const { bookingId, action: driverAction, latitude, longitude, odometer, note } = req.body as bookcarsTypes.DriverActionPayload

    if (!bookingId || !driverAction) {
      res.status(400).send('bookingId and action are required')
      return
    }

    const sessionUser = await User.findById(req.user?._id)
    if (!sessionUser) {
      res.sendStatus(401)
      return
    }

    const booking = await Booking.findById(bookingId)
    if (!booking || !booking.dispatch) {
      res.status(404).send('Trip not found')
      return
    }

    const isStaff = canManage(sessionUser, booking)
    const isAssignedDriver = canDrive(sessionUser, booking.dispatch)
    if (!isStaff && !isAssignedDriver) {
      res.status(403).send('Forbidden')
      return
    }

    const transition = transitions[driverAction]
    if (!transition) {
      res.status(400).send('Invalid action')
      return
    }

    const dispatch = ensureDispatch(booking)
    if (!transition.from.includes(dispatch.status)) {
      res.status(409).send(`Cannot ${driverAction} from ${dispatch.status}`)
      return
    }

    const now = new Date()
    const startEvent = dispatch.events.find((e) => e.status === DispatchStatus.InTrip && typeof e.odometer === 'number')
    if (driverAction === DriverAction.Complete && typeof odometer === 'number' && startEvent?.odometer != null) {
      dispatch.mileage = Math.max(odometer - startEvent.odometer, 0)
    }
    if (driverAction === DriverAction.Complete) {
      const settings = await Setting.findOne({})
      const car = await Car.findById(booking.car).lean()
      const driverId = dispatch.driver
        ? (typeof dispatch.driver === 'object' && dispatch.driver ? dispatch.driver._id : dispatch.driver)
        : null
      const driverProfile = driverId ? await Driver.findOne({ user: new mongoose.Types.ObjectId(driverId) }).lean() : null

      //
      // A charter is billed for the booked period: the trip may end earlier
      // than planned. When the trip runs longer than planned, the actual
      // time is used and the overtime fee applies on top of it.
      //
      const charterEnd = now.getTime() > booking.to.getTime() ? now : booking.to

      const charter = bookcarsHelper.calculateCharterFare({
        serviceType: dispatch.serviceType || CharterServiceType.Daily,
        from: booking.from,
        to: charterEnd,
        hourlyPrice: car?.hourlyPrice ?? undefined,
        dailyPrice: car?.dailyPrice ?? undefined,
        driverHourlyRate: driverProfile?.hourlyRate ?? undefined,
        driverDailyRate: driverProfile?.dailyRate ?? undefined,
        settings: settings ?? undefined,
      })

      const mileage = bookcarsHelper.calculateMileageFee({
        kilometres: dispatch.mileage || 0,
        settings: settings ?? undefined,
      })

      const items = [...charter.items, ...mileage.items]
      const total = Number(items.reduce((sum, item) => sum + item.amount, 0).toFixed(2))

      if (total > 0) {
        dispatch.fare = total
        dispatch.fees = { items, total }
      }
    }

    dispatch.status = transition.to
    dispatch.events.push({
      status: transition.to,
      at: now,
      operator: sessionUser.fullName,
      latitude,
      longitude,
      odometer,
      note,
    })
    if (typeof latitude === 'number' && typeof longitude === 'number') {
      dispatch.driverLocation = { latitude, longitude, at: now }
    }

    await booking.save()

    if (driverAction === DriverAction.Arrive) {
      const requester = dispatch.requester
      const requesterId = typeof requester === 'object' && requester ? requester._id : requester
      if (requesterId) {
        await notifyUser(requesterId, bookingId, 'The driver has arrived.')
      }
    }

    res.status(200).send(booking.dispatch)
  } catch (err) {
    logger.error(`[dispatch.action] ${i18n.t('ERROR')} ${JSON.stringify(req.body)}`, err)
    res.status(400).send(i18n.t('ERROR') + err)
  }
}

/**
 * Report the driver's live location while on a trip.
 *
 * @export
 * @async
 * @param {Request} req
 * @param {Response} res
 */
export const updateLocation = async (req: Request, res: Response) => {
  try {
    const { bookingId, latitude, longitude } = req.body as bookcarsTypes.DriverLocationPayload

    if (!bookingId || typeof latitude !== 'number' || typeof longitude !== 'number') {
      res.status(400).send('bookingId, latitude and longitude are required')
      return
    }

    const sessionUser = await User.findById(req.user?._id)
    if (!sessionUser) {
      res.sendStatus(401)
      return
    }

    const booking = await Booking.findById(bookingId)
    if (!booking || !booking.dispatch) {
      res.status(404).send('Trip not found')
      return
    }

    if (!canManage(sessionUser, booking) && !canDrive(sessionUser, booking.dispatch)) {
      res.status(403).send('Forbidden')
      return
    }

    const dispatch = ensureDispatch(booking)
    dispatch.driverLocation = { latitude, longitude, at: new Date() }
    await booking.save()

    res.sendStatus(200)
  } catch (err) {
    logger.error(`[dispatch.updateLocation] ${i18n.t('ERROR')} ${JSON.stringify(req.body)}`, err)
    res.status(400).send(i18n.t('ERROR') + err)
  }
}

/**
 * List the assignable drivers (staff only).
 *
 * @export
 * @async
 * @param {Request} req
 * @param {Response} res
 */
export const getDrivers = async (req: Request, res: Response) => {
  try {
    const sessionUser = await User.findById(req.user?._id)
    if (
      !sessionUser
      || ![bookcarsTypes.UserType.Admin, bookcarsTypes.UserType.Supplier].includes(sessionUser.type as bookcarsTypes.UserType)
    ) {
      res.status(403).send('Forbidden')
      return
    }

    const users = await User.find({
      type: { $in: [bookcarsTypes.UserType.Driver, bookcarsTypes.UserType.User] },
      active: true,
      blacklisted: { $ne: true },
    }).select('fullName phone').limit(500).lean()

    const profiles = await Driver.find({ user: { $in: users.map((u) => u._id) } }).lean()
    const profileByUser = new Map(profiles.map((p) => [p.user.toString(), p]))

    //
    // The drivers are returned with their profile, so the dispatch board can
    // show what they can serve: the vehicle ranges, the cities and the
    // languages of an inbound traveller.
    //
    const drivers = users.map((user) => {
      const profile = profileByUser.get(user._id.toString())

      return {
        _id: user._id,
        fullName: user.fullName,
        phone: user.phone,
        profile: profile
          ? {
            _id: profile._id,
            languages: profile.languages,
            vehicleRanges: profile.vehicleRanges,
            cities: profile.cities,
            rating: profile.rating,
            status: profile.status,
            dailyRate: profile.dailyRate,
            hourlyRate: profile.hourlyRate,
          }
          : null,
      }
    })

    res.json(drivers)
  } catch (err) {
    logger.error(`[dispatch.getDrivers] ${i18n.t('ERROR')}`, err)
    res.status(400).send(i18n.t('ERROR') + err)
  }
}

/**
 * List the vehicles that can be booked with a driver.
 *
 * The booking search of the rental flow needs a pickup location and a
 * supplier list: a charter does not, it only needs the fleet.
 *
 * @export
 * @async
 * @param {Request} req
 * @param {Response} res
 */
export const getCharterCars = async (req: Request, res: Response) => {
  try {
    const cars = await Car.find({ available: { $ne: false } })
      .select('name image seats range dailyPrice hourlyPrice licensePlate locations')
      .sort({ name: 1 })
      .limit(200)
      .lean()

    res.json(cars)
  } catch (err) {
    logger.error(`[dispatch.getCharterCars] ${i18n.t('ERROR')}`, err)
    res.status(400).send(i18n.t('ERROR') + err)
  }
}

/**
 * List the bookings that still need a driver (staff only).
 *
 * @export
 * @async
 * @param {Request} req
 * @param {Response} res
 */
export const getUnassigned = async (req: Request, res: Response) => {
  try {
    const sessionUser = await User.findById(req.user?._id)
    if (!sessionUser || sessionUser.type === bookcarsTypes.UserType.User || sessionUser.type === bookcarsTypes.UserType.Driver) {
      res.status(403).send('Forbidden')
      return
    }

    const filter: Record<string, unknown> = {
      $or: [
        { dispatch: { $exists: false } },
        { 'dispatch.status': DispatchStatus.Requested },
      ],
    }
    if (sessionUser.type === bookcarsTypes.UserType.Supplier) {
      filter.supplier = sessionUser._id
    }

    const bookings = await Booking.find(filter)
      .sort({ from: 1, _id: 1 })
      .limit(50)
      .populate('car', 'name licensePlate image')
      .lean()

    res.json(bookings)
  } catch (err) {
    logger.error(`[dispatch.getUnassigned] ${i18n.t('ERROR')}`, err)
    res.status(400).send(i18n.t('ERROR') + err)
  }
}

/**
 * Create an internal trip request. The requester picks a company car and the
 * trip points; a dispatcher assigns the driver afterwards.
 *
 * @export
 * @async
 * @param {Request} req
 * @param {Response} res
 */
export const request = async (req: Request, res: Response) => {
  try {
    const {
      carId,
      from,
      to,
      purpose,
      origin,
      destination,
      serviceType,
      passengers,
      luggage,
      childSeat,
      notes,
    } = req.body as bookcarsTypes.RequestTripPayload

    if (!carId || !from || !to) {
      res.status(400).send('carId, from and to are required')
      return
    }

    const sessionUser = await User.findById(req.user?._id)
    if (!sessionUser) {
      res.sendStatus(401)
      return
    }

    const fromDate = new Date(from)
    const toDate = new Date(to)
    if (Number.isNaN(fromDate.getTime()) || Number.isNaN(toDate.getTime()) || fromDate >= toDate) {
      res.status(400).send('Invalid trip dates')
      return
    }

    const car = await Car.findById(carId)
    if (!car) {
      res.status(400).send('Invalid car')
      return
    }

    const locationId = car.locations?.[0]
    if (!locationId) {
      res.status(400).send('The car has no location')
      return
    }

    const booking = await Booking.create({
      supplier: car.supplier,
      car: car._id,
      driver: sessionUser._id,
      pickupLocation: locationId,
      dropOffLocation: locationId,
      from: fromDate,
      to: toDate,
      status: bookcarsTypes.BookingStatus.Reserved,
      price: 0,
      dispatch: {
        requester: sessionUser._id as unknown as string,
        status: DispatchStatus.Requested,
        purpose,
        origin,
        destination,
        serviceType: serviceType || CharterServiceType.Daily,
        passengers,
        luggage,
        childSeat: !!childSeat,
        notes,
        approved: !env.ENABLE_APPROVAL,
        events: [{ status: DispatchStatus.Requested, at: new Date(), operator: sessionUser.fullName }],
      } as bookcarsTypes.DispatchInfo,
    })

    res.status(201).send({ bookingId: booking._id, dispatch: booking.dispatch })
  } catch (err) {
    logger.error(`[dispatch.request] ${i18n.t('ERROR')} ${JSON.stringify(req.body)}`, err)
    res.status(400).send(i18n.t('ERROR') + err)
  }
}

/**
 * Approve or reject an internal trip request (staff only). When approval is
 * disabled in the environment, trips are auto-approved and this is a no-op.
 *
 * @export
 * @async
 * @param {Request} req
 * @param {Response} res
 */
export const approve = async (req: Request, res: Response) => {
  try {
    const { bookingId, approved } = req.body as bookcarsTypes.ApproveDispatchPayload

    if (!bookingId) {
      res.status(400).send('bookingId is required')
      return
    }

    const sessionUser = await User.findById(req.user?._id)
    if (!sessionUser) {
      res.sendStatus(401)
      return
    }

    const booking = await Booking.findById(bookingId)
    if (!booking || !booking.dispatch) {
      res.status(404).send('Trip not found')
      return
    }

    if (!canManage(sessionUser, booking)) {
      res.status(403).send('Forbidden')
      return
    }

    const dispatch = ensureDispatch(booking)
    const now = new Date()

    if (approved) {
      dispatch.approved = true
      dispatch.events.push({ status: dispatch.status, at: now, operator: sessionUser.fullName, note: 'approved' })
    } else {
      dispatch.approved = false
      dispatch.status = DispatchStatus.Cancelled
      dispatch.events.push({ status: DispatchStatus.Cancelled, at: now, operator: sessionUser.fullName, note: 'rejected' })
    }

    await booking.save()

    const requester = dispatch.requester
    const requesterId = typeof requester === 'object' && requester ? requester._id : requester
    if (requesterId) {
      await notifyUser(requesterId, bookingId, approved ? 'Your trip request was approved.' : 'Your trip request was rejected.')
    }

    res.status(200).send(booking.dispatch)
  } catch (err) {
    logger.error(`[dispatch.approve] ${i18n.t('ERROR')} ${JSON.stringify(req.body)}`, err)
    res.status(400).send(i18n.t('ERROR') + err)
  }
}

/**
 * Aggregate trip reports: usage by car and by driver, mileage and internal cost.
 *
 * @export
 * @async
 * @param {Request} req
 * @param {Response} res
 */
export const getReports = async (req: Request, res: Response) => {
  try {
    const sessionUser = await User.findById(req.user?._id)
    if (
      !sessionUser
      || sessionUser.type === bookcarsTypes.UserType.User
      || sessionUser.type === bookcarsTypes.UserType.Driver
    ) {
      res.status(403).send('Forbidden')
      return
    }

    const filter: Record<string, unknown> = { 'dispatch.status': { $exists: true } }
    if (sessionUser.type === bookcarsTypes.UserType.Supplier) {
      filter.supplier = sessionUser._id
    }

    const bookings = await Booking.find(filter)
      .populate('car', 'name')
      .populate('dispatch.driver', 'fullName')
      .lean()

    let totalMileage = 0
    let totalFare = 0
    let completedTrips = 0
    let activeTrips = 0
    const byStatus: Record<string, number> = {}
    const carMap = new Map<string, bookcarsTypes.DispatchReportItem>()
    const driverMap = new Map<string, bookcarsTypes.DispatchReportItem>()

    for (const booking of bookings) {
      const dispatch = (booking as Record<string, any>).dispatch as bookcarsTypes.DispatchInfo | undefined
      if (!dispatch) {
        continue
      }
      byStatus[dispatch.status] = (byStatus[dispatch.status] || 0) + 1
      const mileage = Number(dispatch.mileage || 0)
      const fare = Number(dispatch.fare || 0)
      totalMileage += mileage
      totalFare += fare
      if (dispatch.status === DispatchStatus.Completed) {
        completedTrips += 1
      } else if (dispatch.status !== DispatchStatus.Cancelled) {
        activeTrips += 1
      }

      const car = (booking as Record<string, any>).car as { _id?: unknown, name?: string } | undefined
      const carId = String(car?._id || car || 'unknown')
      const carItem = carMap.get(carId) || { id: carId, label: car?.name || carId, trips: 0, mileage: 0, fare: 0 }
      carItem.trips += 1
      carItem.mileage += mileage
      carItem.fare += fare
      carMap.set(carId, carItem)

      const driver = dispatch.driver as { _id?: unknown, fullName?: string } | undefined
      const driverId = String(driver?._id || driver || 'unassigned')
      const driverItem = driverMap.get(driverId) || { id: driverId, label: driver?.fullName || driverId, trips: 0, mileage: 0, fare: 0 }
      driverItem.trips += 1
      driverItem.mileage += mileage
      driverItem.fare += fare
      driverMap.set(driverId, driverItem)
    }

    const report: bookcarsTypes.DispatchReport = {
      totalTrips: bookings.length,
      completedTrips,
      activeTrips,
      totalMileage: Number(totalMileage.toFixed(2)),
      totalFare: Number(totalFare.toFixed(2)),
      byCar: [...carMap.values()].sort((a, b) => b.trips - a.trips),
      byDriver: [...driverMap.values()].sort((a, b) => b.trips - a.trips),
      byStatus,
    }

    res.json(report)
  } catch (err) {
    logger.error(`[dispatch.getReports] ${i18n.t('ERROR')}`, err)
    res.status(400).send(i18n.t('ERROR') + err)
  }
}
