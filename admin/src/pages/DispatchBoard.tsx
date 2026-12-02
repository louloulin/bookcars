import React, { useCallback, useEffect, useState } from 'react'
import { Alert, Box, Button, Chip, MenuItem, Paper, Select, Stack, Typography } from '@mui/material'
import * as bookcarsTypes from ':bookcars-types'
import Layout from '@/components/Layout'
import WorkspaceHead from '@/components/WorkspaceHead'
import * as DispatchService from '@/services/DispatchService'
import '@/assets/css/workspace.css'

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

const driverName = (booking: bookcarsTypes.Booking) => {
  const driver = booking.dispatch?.driver
  return typeof driver === 'object' && driver ? driver.fullName : ''
}

const formatPoint = (point?: bookcarsTypes.GeoPoint) => {
  if (!point) {
    return '—'
  }
  return point.address || `${point.latitude.toFixed(5)}, ${point.longitude.toFixed(5)}`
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

const DispatchBoard = () => {
  const [user, setUser] = useState<bookcarsTypes.User>()
  const [trips, setTrips] = useState<bookcarsTypes.Booking[]>([])
  const [unassigned, setUnassigned] = useState<bookcarsTypes.Booking[]>([])
  const [drivers, setDrivers] = useState<DispatchService.DispatchDriver[]>([])
  const [driverSel, setDriverSel] = useState<Record<string, string>>({})
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [reports, setReports] = useState<bookcarsTypes.DispatchReport>()

  const chinese = user?.language === 'zh'
  const isStaff = user?.type === bookcarsTypes.UserType.Admin || user?.type === bookcarsTypes.UserType.Supplier
  const isDriver = user?.type === bookcarsTypes.UserType.Driver

  const t = (zh: string, en: string) => (chinese ? zh : en)

  const load = useCallback(async (staff: boolean) => {
    setLoading(true)
    setError('')
    try {
      const result = await DispatchService.getTrips(1, 50)
      setTrips(result.rows || [])
      if (staff) {
        const [drv, unas, rep] = await Promise.all([
          DispatchService.getDrivers(),
          DispatchService.getUnassigned(),
          DispatchService.getReports(),
        ])
        setDrivers(drv || [])
        setUnassigned(unas || [])
        setReports(rep)
      }
    } catch (err) {
      setError((err as Error).message || 'Failed to load')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    if (user) {
      load(user.type === bookcarsTypes.UserType.Admin || user.type === bookcarsTypes.UserType.Supplier)
    }
  }, [user, load])

  const handleAssign = async (bookingId: string) => {
    const driverId = driverSel[bookingId]
    if (!driverId) {
      setError(t('请选择司机', 'Please select a driver'))
      return
    }
    try {
      await DispatchService.assign({ bookingId, driverId })
      setNotice(t('派车成功', 'Driver assigned'))
      await load(true)
    } catch (err) {
      setError((err as Error).message || 'Failed to assign')
    }
  }

  const handleApprove = async (bookingId: string, approved: boolean) => {
    try {
      await DispatchService.approve({ bookingId, approved })
      setNotice(approved ? t('已通过审批', 'Approved') : t('已拒绝', 'Rejected'))
      await load(true)
    } catch (err) {
      setError((err as Error).message || 'Failed')
    }
  }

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
      await load(isStaff)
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
      await load(isStaff)
    } catch (err) {
      setError((err as Error).message || 'Failed')
    }
  }

  return (
    <Layout onLoad={setUser} strict>
      {user && (
        <div className="bookings">
          <WorkspaceHead title={t('派车调度', 'Dispatch')} subtitle={t('内部用车派车与行程闭环', 'Assign drivers and follow trips')} />
          <div className="ws-body ws-body-single">
            <Box sx={{ p: 2, width: '100%' }}>
              {error && <Alert severity="error" sx={{ mb: 2 }} onClose={() => setError('')}>{error}</Alert>}
              {notice && <Alert severity="success" sx={{ mb: 2 }} onClose={() => setNotice('')}>{notice}</Alert>}

              {isStaff && reports && (
                <Paper sx={{ p: 2, mb: 3 }} variant="outlined">
                  <Stack direction="row" spacing={3} flexWrap="wrap">
                    <Typography>{t('用车总数', 'Trips')}: <b>{reports.totalTrips}</b></Typography>
                    <Typography>{t('已完成', 'Completed')}: <b>{reports.completedTrips}</b></Typography>
                    <Typography>{t('进行中', 'Active')}: <b>{reports.activeTrips}</b></Typography>
                    <Typography>{t('总里程', 'Mileage')}: <b>{reports.totalMileage}</b> km</Typography>
                    <Typography>{t('总费用', 'Cost')}: <b>{reports.totalFare}</b></Typography>
                  </Stack>
                </Paper>
              )}

              {isStaff && (
                <Paper sx={{ p: 2, mb: 3 }} variant="outlined">
                  <Typography variant="h6" sx={{ mb: 1 }}>{t('待派车', 'To assign')}</Typography>
                  {unassigned.length === 0 && <Typography color="text.secondary">{t('暂无待派车订单', 'No bookings to assign')}</Typography>}
                  <Stack spacing={1}>
                    {unassigned.map((booking) => (
                      <Stack key={booking._id} direction="row" spacing={1} alignItems="center" flexWrap="wrap">
                        <Typography sx={{ minWidth: 220 }}>
                          {carName(booking) || t('车辆', 'Car')} · {new Date(booking.from).toLocaleString()} → {new Date(booking.to).toLocaleString()}
                        </Typography>
                        {booking.dispatch?.approved === false ? (
                          <>
                            <Chip size="small" color="warning" variant="outlined" label={t('待审批', 'Pending approval')} />
                            <Button variant="contained" size="small" onClick={() => handleApprove(booking._id as string, true)}>
                              {t('通过', 'Approve')}
                            </Button>
                            <Button color="error" size="small" onClick={() => handleApprove(booking._id as string, false)}>
                              {t('拒绝', 'Reject')}
                            </Button>
                          </>
                        ) : (
                          <>
                            <Select
                              size="small"
                              displayEmpty
                              value={driverSel[booking._id as string] || ''}
                              onChange={(e) => setDriverSel((prev) => ({ ...prev, [booking._id as string]: e.target.value }))}
                              sx={{ minWidth: 180 }}
                            >
                              <MenuItem value="" disabled>{t('选择司机', 'Select driver')}</MenuItem>
                              {drivers.map((d) => {
                                const profile = (d as unknown as { profile?: bookcarsTypes.DriverProfile }).profile
                                const hint = profile
                                  ? ` · ${(profile.languages || []).join('/')} · ★${profile.rating}`
                                  : t(' · 无档案', ' · no profile')
                                return (
                                  <MenuItem key={d._id} value={d._id}>
                                    {d.fullName}{d.phone ? ` (${d.phone})` : ''}{hint}
                                  </MenuItem>
                                )
                              })}
                            </Select>
                            <Button variant="contained" size="small" onClick={() => handleAssign(booking._id as string)}>
                              {t('派车', 'Assign')}
                            </Button>
                          </>
                        )}
                      </Stack>
                    ))}
                  </Stack>
                </Paper>
              )}

              <Typography variant="h6" sx={{ mb: 1 }}>
                {isDriver ? t('我的任务', 'My trips') : t('全部行程', 'All trips')}
              </Typography>
              {loading && <Typography color="text.secondary">{t('加载中…', 'Loading…')}</Typography>}
              {!loading && trips.length === 0 && <Typography color="text.secondary">{t('暂无行程', 'No trips')}</Typography>}
              <Stack spacing={1.5}>
                {trips.map((booking) => {
                  const status = booking.dispatch?.status || bookcarsTypes.DispatchStatus.Requested
                  const next = NEXT_ACTION[status]
                  return (
                    <Paper key={booking._id} variant="outlined" sx={{ p: 2 }}>
                      <Stack direction="row" spacing={2} alignItems="center" flexWrap="wrap" justifyContent="space-between">
                        <Stack spacing={0.5}>
                          <Stack direction="row" spacing={1} alignItems="center">
                            <Chip size="small" color={STATUS_COLOR[status]} label={STATUS_LABEL[status]?.[chinese ? 0 : 1] || status} />
                            <Typography fontWeight={600}>{carName(booking) || t('车辆', 'Car')}</Typography>
                            <Typography color="text.secondary">{driverName(booking) || t('未指派', 'Unassigned')}</Typography>
                            {booking.dispatch?.serviceType && (
                              <Chip size="small" variant="outlined" label={SERVICE_LABEL[booking.dispatch.serviceType]?.[chinese ? 0 : 1] || booking.dispatch.serviceType} />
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
                          {typeof booking.dispatch?.mileage === 'number' && (
                            <Typography variant="body2" color="text.secondary">
                              {t('里程', 'Mileage')}: {booking.dispatch.mileage} km
                            </Typography>
                          )}
                        </Stack>
                        <Stack direction="row" spacing={1} flexWrap="wrap">
                          {next && (
                            <Button variant="contained" size="small" onClick={() => handleAction(booking, next)}>
                              {ACTION_LABEL[next][chinese ? 0 : 1]}
                            </Button>
                          )}
                          {status !== bookcarsTypes.DispatchStatus.Completed && status !== bookcarsTypes.DispatchStatus.Cancelled && (
                            <Button color="error" size="small" onClick={() => handleAction(booking, bookcarsTypes.DriverAction.Cancel)}>
                              {ACTION_LABEL[bookcarsTypes.DriverAction.Cancel][chinese ? 0 : 1]}
                            </Button>
                          )}
                          <Button size="small" variant="outlined" onClick={() => handleLocate(booking)}>
                            {t('上报定位', 'Report location')}
                          </Button>
                        </Stack>
                      </Stack>
                    </Paper>
                  )
                })}
              </Stack>
            </Box>
          </div>
        </div>
      )}
    </Layout>
  )
}

export default DispatchBoard
