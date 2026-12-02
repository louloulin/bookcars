import React, { useCallback, useEffect, useState } from 'react'
import { Alert, Box, Button, Chip, Paper, Stack, Typography } from '@mui/material'
import * as bookcarsTypes from ':bookcars-types'
import Layout from '@/components/Layout'
import PageHead from '@/components/PageHead'
import * as DispatchService from '@/services/DispatchService'
import Map from '@/components/Map'
import * as LocationService from '@/services/LocationService'
import '@/assets/css/bookings.css'
import '@/assets/css/map.css'

const NEXT_ACTION: Partial<Record<bookcarsTypes.DispatchStatus, bookcarsTypes.DriverAction>> = {
  [bookcarsTypes.DispatchStatus.Dispatched]: bookcarsTypes.DriverAction.Accept,
  [bookcarsTypes.DispatchStatus.Accepted]: bookcarsTypes.DriverAction.Arrive,
  [bookcarsTypes.DispatchStatus.Arrived]: bookcarsTypes.DriverAction.Start,
  [bookcarsTypes.DispatchStatus.InTrip]: bookcarsTypes.DriverAction.Complete,
}

const ACTION_LABEL: Record<bookcarsTypes.DriverAction, [string, string]> = {
  [bookcarsTypes.DriverAction.Accept]: ['接受任务', 'Accept'],
  [bookcarsTypes.DriverAction.Arrive]: ['已到达', 'Arrived'],
  [bookcarsTypes.DriverAction.Start]: ['开始行程', 'Start trip'],
  [bookcarsTypes.DriverAction.Complete]: ['完成行程', 'Complete'],
  [bookcarsTypes.DriverAction.Cancel]: ['取消', 'Cancel'],
}

const STATUS_LABEL: Record<string, [string, string]> = {
  [bookcarsTypes.DispatchStatus.Requested]: ['待派车', 'Requested'],
  [bookcarsTypes.DispatchStatus.Dispatched]: ['待接单', 'Dispatched'],
  [bookcarsTypes.DispatchStatus.Accepted]: ['已接单', 'Accepted'],
  [bookcarsTypes.DispatchStatus.Arrived]: ['已到达', 'Arrived'],
  [bookcarsTypes.DispatchStatus.InTrip]: ['行程中', 'In trip'],
  [bookcarsTypes.DispatchStatus.Completed]: ['已完成', 'Completed'],
  [bookcarsTypes.DispatchStatus.Cancelled]: ['已取消', 'Cancelled'],
}

const SERVICE_LABEL: Record<string, [string, string]> = {
  [bookcarsTypes.CharterServiceType.AirportTransfer]: ['接送机', 'Airport transfer'],
  [bookcarsTypes.CharterServiceType.Hourly]: ['小时包车', 'Hourly charter'],
  [bookcarsTypes.CharterServiceType.Daily]: ['日包车', 'Daily charter'],
  [bookcarsTypes.CharterServiceType.MultiDay]: ['多日包车', 'Multi-day charter'],
  [bookcarsTypes.CharterServiceType.Tour]: ['包车游览', 'Guided tour'],
}

const STATUS_COLOR: Record<string, 'default' | 'info' | 'warning' | 'success' | 'error'> = {
  [bookcarsTypes.DispatchStatus.Requested]: 'default',
  [bookcarsTypes.DispatchStatus.Dispatched]: 'info',
  [bookcarsTypes.DispatchStatus.Accepted]: 'info',
  [bookcarsTypes.DispatchStatus.Arrived]: 'warning',
  [bookcarsTypes.DispatchStatus.InTrip]: 'warning',
  [bookcarsTypes.DispatchStatus.Completed]: 'success',
  [bookcarsTypes.DispatchStatus.Cancelled]: 'error',
}

const carName = (booking: bookcarsTypes.Booking) => {
  const car = booking.car
  return typeof car === 'object' && car ? car.name : ''
}

const formatPoint = (point?: bookcarsTypes.GeoPoint) =>
  point ? point.address || `${point.latitude.toFixed(5)}, ${point.longitude.toFixed(5)}` : '—'

const buildPoints = (booking: bookcarsTypes.Booking, chinese: boolean): bookcarsTypes.Location[] => {
  const points: bookcarsTypes.Location[] = []
  const push = (id: string, name: string, latitude?: number, longitude?: number) => {
    if (latitude && longitude) {
      points.push({ _id: id, name, latitude, longitude } as unknown as bookcarsTypes.Location)
    }
  }
  const location = booking.dispatch?.driverLocation
  const origin = booking.dispatch?.origin
  const destination = booking.dispatch?.destination
  if (location) {
    push('driver', chinese ? '司机' : 'Driver', location.latitude, location.longitude)
  }
  if (origin) {
    push('origin', chinese ? '起点' : 'Origin', origin.latitude, origin.longitude)
  }
  if (destination) {
    push('destination', chinese ? '终点' : 'Destination', destination.latitude, destination.longitude)
  }
  return points
}

const getPosition = (): Promise<GeolocationPosition | null> =>
  new Promise((resolve) => {
    if (typeof navigator === 'undefined' || !navigator.geolocation) {
      resolve(null)
      return
    }
    navigator.geolocation.getCurrentPosition(
      (pos) => resolve(pos),
      () => resolve(null),
      { enableHighAccuracy: true, timeout: 8000 },
    )
  })

const MyTrips = () => {
  const [user, setUser] = useState<bookcarsTypes.User>()
  const [trips, setTrips] = useState<bookcarsTypes.Booking[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [etas, setEtas] = useState<Record<string, { distance: number, duration: number, source: string }>>({})

  const chinese = user?.language === 'zh'
  const t = (zh: string, en: string) => (chinese ? zh : en)

  const load = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const result = await DispatchService.getTrips(1, 50)
      setTrips(result.rows || [])
    } catch (err) {
      setError((err as Error).message || 'Failed to load')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    if (user) {
      load()
    }
  }, [user, load])

  useEffect(() => {
    let cancelled = false
    const compute = async () => {
      const next: Record<string, { distance: number, duration: number, source: string }> = {}
      for (const booking of trips) {
        const location = booking.dispatch?.driverLocation
        const destination = booking.dispatch?.destination
        if (location && destination && destination.latitude && destination.longitude) {
          try {
            const res = await LocationService.getDistance(
              `${location.longitude},${location.latitude}`,
              `${destination.longitude},${destination.latitude}`,
            )
            next[booking._id as string] = res.data
          } catch {
            // ETA is best-effort; failures are ignored
          }
        }
      }
      if (!cancelled) {
        setEtas(next)
      }
    }
    compute()
    return () => {
      cancelled = true
    }
  }, [trips])

  const handleAction = async (booking: bookcarsTypes.Booking, action: bookcarsTypes.DriverAction) => {
    const bookingId = booking._id as string
    const pos = await getPosition()
    let odometer: number | undefined
    if (action === bookcarsTypes.DriverAction.Complete) {
      const input = window.prompt(t('请输入结束里程表读数（可选）', 'Enter end odometer (optional)'), '')
      if (input) {
        const parsed = Number.parseFloat(input)
        if (!Number.isNaN(parsed)) {
          odometer = parsed
        }
      }
    }
    try {
      await DispatchService.action({
        bookingId,
        action,
        latitude: pos?.coords.latitude,
        longitude: pos?.coords.longitude,
        odometer,
      })
      setNotice(t('操作成功', 'Done'))
      await load()
    } catch (err) {
      setError((err as Error).message || 'Failed')
    }
  }

  const handleLocate = async (booking: bookcarsTypes.Booking) => {
    const pos = await getPosition()
    if (!pos) {
      setError(t('无法获取定位', 'Location unavailable'))
      return
    }
    try {
      await DispatchService.updateLocation({
        bookingId: booking._id as string,
        latitude: pos.coords.latitude,
        longitude: pos.coords.longitude,
      })
      setNotice(t('位置已上报', 'Location reported'))
      await load()
    } catch (err) {
      setError((err as Error).message || 'Failed')
    }
  }

  return (
    <Layout onLoad={(u) => setUser(u)} strict>
      {user && (
        <div className="bookings page-shell">
          <PageHead
            title={t('我的用车行程', 'My trips')}
            subtitle={t('查看并推进指派给你的行程，或跟踪你自己发起的用车', 'Follow the trips assigned to you or the ones you requested')}
          />
          <Box sx={{ p: 2 }}>
            {error && <Alert severity="error" sx={{ mb: 2 }} onClose={() => setError('')}>{error}</Alert>}
            {notice && <Alert severity="success" sx={{ mb: 2 }} onClose={() => setNotice('')}>{notice}</Alert>}
            {loading && <Typography color="text.secondary">{t('加载中…', 'Loading…')}</Typography>}
            {!loading && trips.length === 0 && (
              <Typography color="text.secondary">{t('暂无行程', 'No trips yet')}</Typography>
            )}
            <Stack spacing={1.5}>
              {trips.map((booking) => {
                const status = booking.dispatch?.status || bookcarsTypes.DispatchStatus.Requested
                const next = NEXT_ACTION[status]
                const driver = booking.dispatch?.driver
                const driverId = typeof driver === 'object' && driver ? driver._id : driver
                const isAssignedDriver = !!driverId && driverId === user._id
                return (
                  <Paper key={booking._id} variant="outlined" sx={{ p: 2 }}>
                    <Stack direction="row" spacing={2} alignItems="center" flexWrap="wrap" justifyContent="space-between">
                      <Stack spacing={0.5}>
                        <Stack direction="row" spacing={1} alignItems="center">
                          <Chip size="small" color={STATUS_COLOR[status]} label={STATUS_LABEL[status]?.[chinese ? 0 : 1] || status} />
                          <Typography fontWeight={600}>{carName(booking) || t('车辆', 'Car')}</Typography>
                          {booking.dispatch?.approved === false && (
                            <Chip size="small" color="warning" variant="outlined" label={t('待审批', 'Pending approval')} />
                          )}
                          {isAssignedDriver && <Chip size="small" variant="outlined" label={t('我是司机', 'I am the driver')} />}
                          {booking.dispatch?.serviceType && (
                            <Chip
                              size="small"
                              color="primary"
                              variant="outlined"
                              label={SERVICE_LABEL[booking.dispatch.serviceType]?.[chinese ? 0 : 1] || booking.dispatch.serviceType}
                            />
                          )}
                        </Stack>
                        <Typography variant="body2" color="text.secondary">
                          {t('起点', 'From')}: {formatPoint(booking.dispatch?.origin)}
                        </Typography>
                        <Typography variant="body2" color="text.secondary">
                          {t('终点', 'To')}: {formatPoint(booking.dispatch?.destination)}
                        </Typography>
                        {(booking.dispatch?.passengers || booking.dispatch?.luggage || booking.dispatch?.childSeat) && (
                          <Typography variant="body2" color="text.secondary">
                            {t('乘客', 'Passengers')}: {booking.dispatch.passengers ?? '—'}
                            {t(' · 行李', ' · Luggage')}: {booking.dispatch.luggage ?? '—'}
                            {booking.dispatch.childSeat ? ` · ${t('需儿童座椅', 'Child seat')}` : ''}
                          </Typography>
                        )}
                        {booking.dispatch?.notes && (
                          <Typography variant="body2" color="text.secondary">
                            {t('备注', 'Notes')}: {booking.dispatch.notes}
                          </Typography>
                        )}
                        <Typography variant="body2" color="text.secondary">
                          {new Date(booking.from).toLocaleString()} → {new Date(booking.to).toLocaleString()}
                        </Typography>
                        {typeof booking.dispatch?.mileage === 'number' && (
                          <Typography variant="body2" color="text.secondary">{t('里程', 'Mileage')}: {booking.dispatch.mileage} km</Typography>
                        )}
                        {typeof booking.dispatch?.fare === 'number' && (
                          <Typography variant="body2" color="text.secondary">{t('内部费用', 'Internal cost')}: {booking.dispatch.fare}</Typography>
                        )}
                      </Stack>
                      <Stack direction="row" spacing={1} flexWrap="wrap">
                        {isAssignedDriver && next && (
                          <Button variant="contained" size="small" onClick={() => handleAction(booking, next)}>
                            {ACTION_LABEL[next][chinese ? 0 : 1]}
                          </Button>
                        )}
                        {isAssignedDriver && status !== bookcarsTypes.DispatchStatus.Completed && status !== bookcarsTypes.DispatchStatus.Cancelled && (
                          <Button color="error" size="small" onClick={() => handleAction(booking, bookcarsTypes.DriverAction.Cancel)}>
                            {ACTION_LABEL[bookcarsTypes.DriverAction.Cancel][chinese ? 0 : 1]}
                          </Button>
                        )}
                        {isAssignedDriver && (
                          <Button size="small" variant="outlined" onClick={() => handleLocate(booking)}>
                            {t('上报定位', 'Report location')}
                          </Button>
                        )}
                      </Stack>
                    </Stack>
                    {status === bookcarsTypes.DispatchStatus.InTrip && booking.dispatch?.driverLocation && (
                      <Box sx={{ mt: 1.5 }}>
                        {etas[booking._id as string] && (
                          <Typography variant="body2" color="text.secondary" sx={{ mb: 0.5 }}>
                            {t('距目的地', 'To destination')}: {(etas[booking._id as string].distance / 1000).toFixed(1)} km · {Math.round(etas[booking._id as string].duration / 60)} min
                          </Typography>
                        )}
                        <Map
                          className="trip-map"
                          position={[booking.dispatch.driverLocation.latitude, booking.dispatch.driverLocation.longitude]}
                          initialZoom={13}
                          locations={buildPoints(booking, chinese)}
                        />
                      </Box>
                    )}
                  </Paper>
                )
              })}
            </Stack>
          </Box>
        </div>
      )}
    </Layout>
  )
}

export default MyTrips
