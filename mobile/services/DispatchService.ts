import axiosInstance from './axiosInstance'
import * as UserService from './UserService'
import * as bookcarsTypes from ':bookcars-types'

export interface TripsResult {
  rows: bookcarsTypes.Booking[]
  page: number
  size: number
  rowCount: number
  pageCount: number
}

/**
 * Get the trips visible to the current user (assigned driver or requester).
 *
 * @param {number} page
 * @param {number} size
 * @returns {Promise<TripsResult>}
 */
export const getTrips = async (page: number, size: number): Promise<TripsResult> => {
  const headers = await UserService.authHeader()
  return axiosInstance
    .get(`/api/dispatch/trips/${page}/${size}`, { headers })
    .then((res) => res.data)
}

/**
 * Advance the trip lifecycle.
 *
 * @param {bookcarsTypes.DriverActionPayload} payload
 * @returns {Promise<bookcarsTypes.DispatchInfo>}
 */
export const action = async (payload: bookcarsTypes.DriverActionPayload): Promise<bookcarsTypes.DispatchInfo> => {
  const headers = await UserService.authHeader()
  return axiosInstance
    .post('/api/dispatch/action', payload, { headers })
    .then((res) => res.data)
}

/**
 * Report the driver's live location.
 *
 * @param {bookcarsTypes.DriverLocationPayload} payload
 * @returns {Promise<void>}
 */
export const updateLocation = async (payload: bookcarsTypes.DriverLocationPayload): Promise<void> => {
  const headers = await UserService.authHeader()
  await axiosInstance.post('/api/dispatch/location', payload, { headers })
}

/**
 * Submit an internal trip request.
 *
 * @param {bookcarsTypes.RequestTripPayload} payload
 * @returns {Promise<{ bookingId: string, dispatch: bookcarsTypes.DispatchInfo }>}
 */
export const request = async (payload: bookcarsTypes.RequestTripPayload): Promise<{ bookingId: string, dispatch: bookcarsTypes.DispatchInfo }> => {
  const headers = await UserService.authHeader()
  return axiosInstance
    .post('/api/dispatch/request', payload, { headers })
    .then((res) => res.data)
}
