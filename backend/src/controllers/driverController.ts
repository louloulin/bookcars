import { Request, Response } from 'express'
import * as bookcarsTypes from ':bookcars-types'
import Driver from '../models/Driver'
import User from '../models/User'
import * as env from '../config/env.config'
import * as logger from '../utils/logger'
import i18n from '../lang/i18n'

/**
 * Make sure the session user is allowed to manage the driver profiles.
 */
const canManage = (sessionUser: env.User) =>
  [bookcarsTypes.UserType.Admin, bookcarsTypes.UserType.Supplier].includes(sessionUser.type as bookcarsTypes.UserType)

/**
 * List the driver profiles with the user details.
 *
 * @export
 * @async
 * @param {Request} req
 * @param {Response} res
 */
export const getDrivers = async (req: Request, res: Response) => {
  try {
    const sessionUser = await User.findById(req.user?._id)

    if (!sessionUser || !canManage(sessionUser)) {
      res.status(403).send('Forbidden')
      return
    }

    const drivers = await Driver.find().populate('user', 'fullName phone email').sort({ fullName: 1 }).lean()

    res.json(drivers)
  } catch (err) {
    logger.error(`[driver.getDrivers] ${i18n.t('ERROR')}`, err)
    res.status(400).send(i18n.t('ERROR') + err)
  }
}

/**
 * Create or update the profile of a driver.
 *
 * @export
 * @async
 * @param {Request} req
 * @param {Response} res
 */
export const upsertDriver = async (req: Request, res: Response) => {
  try {
    const {
      userId,
      licenseType,
      licenseExpiry,
      languages,
      vehicleRanges,
      cities,
      rating,
      status,
      dailyRate,
      hourlyRate,
    } = req.body as bookcarsTypes.UpsertDriverPayload

    if (!userId) {
      res.status(400).send('userId is required')
      return
    }

    const sessionUser = await User.findById(req.user?._id)

    if (!sessionUser || !canManage(sessionUser)) {
      res.status(403).send('Forbidden')
      return
    }

    const user = await User.findById(userId)

    if (!user) {
      res.status(404).send('User not found')
      return
    }

    const profile = await Driver.findOneAndUpdate(
      { user: user._id },
      {
        $set: {
          licenseType,
          licenseExpiry,
          languages: languages ?? [],
          vehicleRanges: vehicleRanges ?? [],
          cities: cities ?? [],
          rating: rating ?? 5,
          status: status ?? bookcarsTypes.DriverStatus.Available,
          dailyRate: dailyRate ?? 0,
          hourlyRate: hourlyRate ?? 0,
        },
      },
      { upsert: true, new: true },
    ).lean()

    res.status(200).send(profile)
  } catch (err) {
    logger.error(`[driver.upsertDriver] ${i18n.t('ERROR')} ${JSON.stringify(req.body)}`, err)
    res.status(400).send(i18n.t('ERROR') + err)
  }
}

/**
 * Delete a driver profile.
 *
 * @export
 * @async
 * @param {Request} req
 * @param {Response} res
 */
export const deleteDriver = async (req: Request, res: Response) => {
  try {
    const sessionUser = await User.findById(req.user?._id)

    if (!sessionUser || !canManage(sessionUser)) {
      res.status(403).send('Forbidden')
      return
    }

    await Driver.findByIdAndDelete(req.params.id)

    res.sendStatus(200)
  } catch (err) {
    logger.error(`[driver.deleteDriver] ${i18n.t('ERROR')}`, err)
    res.status(400).send(i18n.t('ERROR') + err)
  }
}
