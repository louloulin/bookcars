import { Schema, model } from 'mongoose'
import * as bookcarsTypes from ':bookcars-types'
import * as env from '../config/env.config'

/**
 * The driver profile.
 *
 * A driver is always backed by a user account: the profile holds what the
 * driver can serve (vehicle ranges, cities, languages) and how they are
 * rated, which is what the dispatch board matches against the incoming
 * tour orders.
 */
const driverSchema = new Schema<env.Driver>(
  {
    user: {
      type: Schema.Types.ObjectId,
      required: [true, "can't be blank"],
      ref: 'User',
      index: true,
    },
    licenseType: {
      type: String,
      trim: true,
      maxlength: 80,
    },
    licenseExpiry: {
      type: Date,
    },
    /**
     * The languages the driver can communicate in.
     */
    languages: {
      type: [String],
      default: ['en', 'zh'],
    },
    /**
     * The vehicle ranges the driver is allowed to serve.
     */
    vehicleRanges: {
      type: [String],
      default: [],
    },
    /**
     * The names of the cities the driver can serve.
     */
    cities: {
      type: [String],
      default: [],
    },
    rating: {
      type: Number,
      default: 5,
      min: 0,
      max: 5,
    },
    status: {
      type: String,
      enum: Object.values(bookcarsTypes.DriverStatus),
      default: bookcarsTypes.DriverStatus.Available,
    },
    /**
     * The rates of the driver, used when the vehicle rate does not already
     * include the driver.
     */
    dailyRate: {
      type: Number,
      default: 0,
      min: 0,
    },
    hourlyRate: {
      type: Number,
      default: 0,
      min: 0,
    },
  },
  {
    timestamps: true,
    strict: true,
    collection: 'Driver',
  },
)

driverSchema.index({ user: 1 }, { unique: true })

const Driver = model<env.Driver>('Driver', driverSchema)

export default Driver
