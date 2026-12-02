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
 * Submit an internal trip request.
 */
export const request = (payload: bookcarsTypes.RequestTripPayload): Promise<{ bookingId: string, dispatch: bookcarsTypes.DispatchInfo }> =>
  axiosInstance
    .post('/api/dispatch/request', payload, { withCredentials: true })
    .then((res) => res.data)

/**
 * Get the trips visible to the current user (assigned driver or requester).
 */
export const getTrips = (page: number, size: number): Promise<TripsResult> =>
  axiosInstance
    .get(`/api/dispatch/trips/${page}/${size}`, { withCredentials: true })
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
