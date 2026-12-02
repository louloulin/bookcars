import express from 'express'
import routeNames from '../config/dispatchRoutes.config'
import authJwt from '../middlewares/authJwt'
import * as dispatchController from '../controllers/dispatchController'

const routes = express.Router()

// Dispatch a booking to a driver (staff only)
routes.post(routeNames.assign, authJwt.verifyToken, authJwt.authSupplier, dispatchController.assign)

// Trips visible to the session user (driver sees own trips)
routes.get(routeNames.getTrips, authJwt.verifyToken, dispatchController.getTrips)

// Advance the trip lifecycle and report the driver's live position
routes.post(routeNames.action, authJwt.verifyToken, dispatchController.action)
routes.post(routeNames.location, authJwt.verifyToken, dispatchController.updateLocation)

// Staff helpers: assignable drivers and bookings that still need a driver
routes.get(routeNames.drivers, authJwt.verifyToken, authJwt.authSupplier, dispatchController.getDrivers)
routes.get(routeNames.unassigned, authJwt.verifyToken, authJwt.authSupplier, dispatchController.getUnassigned)

// The fleet that can be booked with a driver
routes.get(routeNames.charterCars, authJwt.verifyTokenOptional, dispatchController.getCharterCars)

// Internal trip request (any signed-in user), approval and reports (staff)
routes.post(routeNames.request, authJwt.verifyToken, dispatchController.request)
routes.post(routeNames.approve, authJwt.verifyToken, authJwt.authSupplier, dispatchController.approve)
routes.get(routeNames.reports, authJwt.verifyToken, authJwt.authSupplier, dispatchController.getReports)

export default routes
