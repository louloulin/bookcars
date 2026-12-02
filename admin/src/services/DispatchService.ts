import * as bookcarsTypes from ':bookcars-types'
import axiosInstance from './axiosInstance'

export interface TripsResult {
  rows: bookcarsTypes.Booking[]
  page: number
  size: number
  rowCount: number
  pageCount: number
}

/**
 * Get the trips visible to the current user (driver sees own trips).
 */
export const getTrips = (page: number, size: number): Promise<TripsResult> =>
  axiosInstance
    .get(`/api/dispatch/trips/${page}/${size}`, { withCredentials: true })
    .then((res) => res.data)

/**
 * Assign a driver to a booking.
 */
export const assign = (payload: bookcarsTypes.AssignDispatchPayload): Promise<bookcarsTypes.DispatchInfo> =>
  axiosInstance
    .post('/api/dispatch/assign', payload, { withCredentials: true })
    .then((res) => res.data)

/**
 * Advance the trip lifecycle.
 */
export const action = (payload: bookcarsTypes.DriverActionPayload): Promise<bookcarsTypes.DispatchInfo> =>
  axiosInstance
    .post('/api/dispatch/action', payload, { withCredentials: true })
    .then((res) => res.data)

/**
 * Report the driver's live location.
 */
export const updateLocation = (payload: bookcarsTypes.DriverLocationPayload): Promise<void> =>
  axiosInstance
    .post('/api/dispatch/location', payload, { withCredentials: true })
    .then(() => undefined)

/**
 * Approve or reject an internal trip request (staff only).
 */
export const approve = (payload: bookcarsTypes.ApproveDispatchPayload): Promise<bookcarsTypes.DispatchInfo> =>
  axiosInstance
    .post('/api/dispatch/approve', payload, { withCredentials: true })
    .then((res) => res.data)

/**
 * Trip reports: usage by car and by driver, mileage and internal cost.
 */
export const getReports = (): Promise<bookcarsTypes.DispatchReport> =>
  axiosInstance
    .get('/api/dispatch/reports', { withCredentials: true })
    .then((res) => res.data)

export interface DispatchDriver {
  _id: string
  fullName: string
  phone?: string
  profile?: bookcarsTypes.DriverProfile | null
}

/**
 * List the assignable drivers (staff only).
 */
export const getDrivers = (): Promise<DispatchDriver[]> =>
  axiosInstance
    .get('/api/dispatch/drivers', { withCredentials: true })
    .then((res) => res.data)

/**
 * List the bookings that still need a driver (staff only).
 */
export const getUnassigned = (): Promise<bookcarsTypes.Booking[]> =>
  axiosInstance
    .get('/api/dispatch/unassigned', { withCredentials: true })
    .then((res) => res.data)
