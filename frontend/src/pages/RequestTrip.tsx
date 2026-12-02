import React, { useCallback, useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Alert, Button, MenuItem, Paper, Select, Stack, TextField } from '@mui/material'
import * as bookcarsTypes from ':bookcars-types'
import Layout from '@/components/Layout'
import PageHead from '@/components/PageHead'
import * as CarService from '@/services/CarService'
import * as DispatchService from '@/services/DispatchService'
import '@/assets/css/bookings.css'

const pad = (n: number) => String(n).padStart(2, '0')
const toLocalInput = (date: Date) =>
  `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(date.getHours())}:${pad(date.getMinutes())}`

const RequestTrip = () => {
  const navigate = useNavigate()
  const [user, setUser] = useState<bookcarsTypes.User>()
  const [cars, setCars] = useState<bookcarsTypes.Car[]>([])
  const [carId, setCarId] = useState('')
  const [from, setFrom] = useState(toLocalInput(new Date(Date.now() + 3600 * 1000)))
  const [to, setTo] = useState(toLocalInput(new Date(Date.now() + 7200 * 1000)))
  const [purpose, setPurpose] = useState('')
  const [origin, setOrigin] = useState('')
  const [destination, setDestination] = useState('')
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [submitting, setSubmitting] = useState(false)

  const chinese = user?.language === 'zh'
  const t = useCallback((zh: string, en: string) => (chinese ? zh : en), [chinese])

  useEffect(() => {
    CarService.getCars({ includeAlreadyBookedCars: true }, 1, 100)
      .then((data) => {
        const result = data && data.length > 0 ? data[0] : undefined
        setCars(result?.resultData || [])
      })
      .catch(() => setError(t('车辆加载失败', 'Failed to load cars')))
  }, [t])

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!carId || !from || !to) {
      setError(t('请选择车辆和起止时间', 'Car and dates are required'))
      return
    }
    setSubmitting(true)
    setError('')
    setNotice('')
    try {
      const point = (address: string) => (address ? { address, latitude: 0, longitude: 0 } : undefined)
      await DispatchService.request({
        carId,
        from: new Date(from),
        to: new Date(to),
        purpose: purpose || undefined,
        origin: point(origin),
        destination: point(destination),
      })
      setNotice(t('用车申请已提交，等待调度派车', 'Trip request submitted'))
      setTimeout(() => navigate('/my-trips'), 900)
    } catch (err) {
      setError((err as Error).message || 'Failed')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <Layout onLoad={(u) => setUser(u)} strict>
      {user && (
        <div className="bookings page-shell">
          <PageHead
            title={t('申请用车', 'Request a trip')}
            subtitle={t('选择车辆并填写行程，提交后由调度指派司机', 'Pick a car and the trip details; a dispatcher assigns the driver')}
          />
          <Paper sx={{ p: 2, m: 2, maxWidth: 640 }} variant="outlined">
            <form onSubmit={submit}>
              <Stack spacing={2}>
                {error && <Alert severity="error" onClose={() => setError('')}>{error}</Alert>}
                {notice && <Alert severity="success">{notice}</Alert>}
                <Select displayEmpty size="small" value={carId} onChange={(e) => setCarId(e.target.value)}>
                  <MenuItem value="" disabled>{t('选择车辆', 'Select car')}</MenuItem>
                  {cars.map((car) => (
                    <MenuItem key={car._id} value={car._id}>
                      {car.name}{car.licensePlate ? ` · ${car.licensePlate}` : ''}
                    </MenuItem>
                  ))}
                </Select>
                <TextField
                  label={t('开始时间', 'Start')}
                  type="datetime-local"
                  value={from}
                  onChange={(e) => setFrom(e.target.value)}
                  slotProps={{ inputLabel: { shrink: true } }}
                  size="small"
                />
                <TextField
                  label={t('结束时间', 'End')}
                  type="datetime-local"
                  value={to}
                  onChange={(e) => setTo(e.target.value)}
                  slotProps={{ inputLabel: { shrink: true } }}
                  size="small"
                />
                <TextField label={t('起点地址', 'Origin')} value={origin} onChange={(e) => setOrigin(e.target.value)} size="small" />
                <TextField label={t('终点地址', 'Destination')} value={destination} onChange={(e) => setDestination(e.target.value)} size="small" />
                <TextField
                  label={t('用车事由', 'Purpose')}
                  value={purpose}
                  onChange={(e) => setPurpose(e.target.value)}
                  multiline
                  minRows={2}
                  size="small"
                />
                <Button type="submit" variant="contained" disabled={submitting}>
                  {t('提交申请', 'Submit')}
                </Button>
              </Stack>
            </form>
          </Paper>
        </div>
      )}
    </Layout>
  )
}

export default RequestTrip
