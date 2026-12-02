import express from 'express'
import routeNames from '../config/driverRoutes.config'
import authJwt from '../middlewares/authJwt'
import * as driverController from '../controllers/driverController'

const routes = express.Router()

// The driver profiles: what a driver can serve and how they are rated
routes.get(routeNames.getDrivers, authJwt.verifyToken, authJwt.authSupplier, driverController.getDrivers)
routes.post(routeNames.upsertDriver, authJwt.verifyToken, authJwt.authSupplier, driverController.upsertDriver)
routes.delete(routeNames.deleteDriver, authJwt.verifyToken, authJwt.authSupplier, driverController.deleteDriver)

export default routes
