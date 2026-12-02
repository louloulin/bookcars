import * as bookcarsTypes from ':bookcars-types'
import axiosInstance from './axiosInstance'

export interface DriverWithUser extends bookcarsTypes.DriverProfile {
  user: bookcarsTypes.User
}

/**
 * List the driver profiles.
 */
export const getDrivers = (): Promise<DriverWithUser[]> =>
  axiosInstance
    .get('/api/drivers', { withCredentials: true })
    .then((res) => res.data)

/**
 * Create or update the profile of a driver.
 */
export const upsertDriver = (payload: bookcarsTypes.UpsertDriverPayload): Promise<bookcarsTypes.DriverProfile> =>
  axiosInstance
    .post('/api/driver', payload, { withCredentials: true })
    .then((res) => res.data)

/**
 * Delete a driver profile.
 */
export const deleteDriver = (id: string): Promise<void> =>
  axiosInstance
    .delete(`/api/delete-driver/${id}`, { withCredentials: true })
    .then(() => undefined)
