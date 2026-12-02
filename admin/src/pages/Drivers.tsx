import React, { useCallback, useEffect, useState } from 'react'
import {
  Alert,
  Box,
  Button,
  Chip,
  FormControl,
  IconButton,
  InputLabel,
  MenuItem,
  Paper,
  Select,
  Stack,
  TextField,
  Typography,
} from '@mui/material'
import DeleteOutlineIcon from '@mui/icons-material/DeleteOutline'
import * as bookcarsTypes from ':bookcars-types'
import Layout from '@/components/Layout'
import WorkspaceHead from '@/components/WorkspaceHead'
import * as DriverService from '@/services/DriverService'
import * as UserService from '@/services/UserService'
import '@/assets/css/workspace.css'

const RANGE_LABEL: Record<string, string> = {
  [bookcarsTypes.CarRange.Mini]: '轿车 Mini',
  [bookcarsTypes.CarRange.Midi]: '商务车 Midi',
  [bookcarsTypes.CarRange.Maxi]: '商务车 Maxi',
  [bookcarsTypes.CarRange.Scooter]: '踏板车 Scooter',
  [bookcarsTypes.CarRange.Bus]: '巴士 Bus',
  [bookcarsTypes.CarRange.Truck]: '卡车 Truck',
  [bookcarsTypes.CarRange.Caravan]: '房车 Caravan',
}

const LANGUAGES: { code: string, label: string }[] = [
  { code: 'en', label: 'English' },
  { code: 'zh', label: '中文' },
  { code: 'ja', label: '日本語' },
  { code: 'fr', label: 'Français' },
  { code: 'de', label: 'Deutsch' },
  { code: 'es', label: 'Español' },
  { code: 'it', label: 'Italiano' },
  { code: 'pt', label: 'Português' },
]

const STATUS_LABEL: Record<string, string> = {
  [bookcarsTypes.DriverStatus.Available]: '可派单',
  [bookcarsTypes.DriverStatus.Busy]: '出车中',
  [bookcarsTypes.DriverStatus.OffDuty]: '休息中',
}

const emptyForm = (): bookcarsTypes.UpsertDriverPayload => ({
  userId: '',
  licenseType: '',
  languages: ['en'],
  vehicleRanges: [],
  cities: [],
  rating: 5,
  status: bookcarsTypes.DriverStatus.Available,
  dailyRate: 0,
  hourlyRate: 0,
})

const Drivers = () => {
  const [user, setUser] = useState<bookcarsTypes.User>()
  const [drivers, setDrivers] = useState<DriverService.DriverWithUser[]>([])
  const [candidates, setCandidates] = useState<bookcarsTypes.User[]>([])
  const [form, setForm] = useState<bookcarsTypes.UpsertDriverPayload>(emptyForm())
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')

  const chinese = user?.language === 'zh'
  const t = (zh: string, en: string) => (chinese ? zh : en)

  const load = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const [profiles, people] = await Promise.all([
        DriverService.getDrivers(),
        UserService.getUsers({ user: '', types: [bookcarsTypes.UserType.Driver] }, '', 1, 100),
      ])
      setDrivers(profiles || [])
      const people2 = people as unknown as { resultData?: bookcarsTypes.User[] } | bookcarsTypes.User[] | undefined
      setCandidates((Array.isArray(people2) ? people2 : people2?.resultData || []) as bookcarsTypes.User[])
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

  const toggleLanguage = (code: string) => {
    const current = form.languages || []
    const next = current.includes(code) ? current.filter((l) => l !== code) : [...current, code]
    setForm({ ...form, languages: next })
  }

  const toggleRange = (range: string) => {
    const current = form.vehicleRanges || []
    const next = current.includes(range) ? current.filter((r) => r !== range) : [...current, range]
    setForm({ ...form, vehicleRanges: next })
  }

  const handleSubmit = async () => {
    if (!form.userId) {
      setError(t('请选择司机账号', 'Please select a driver account'))
      return
    }
    try {
      setError('')
      setNotice('')
      await DriverService.upsertDriver({
        ...form,
        cities: (form.cities || []).filter(Boolean),
      })
      setNotice(t('档案已保存', 'Profile saved'))
      setForm(emptyForm())
      await load()
    } catch (err) {
      setError((err as Error).message || 'Failed to save')
    }
  }

  const handleDelete = async (id: string) => {
    try {
      await DriverService.deleteDriver(id)
      setNotice(t('档案已删除', 'Profile deleted'))
      await load()
    } catch (err) {
      setError((err as Error).message || 'Failed to delete')
    }
  }

  return (
    <Layout onLoad={setUser} strict>
      {user && (
        <div className="bookings">
          <WorkspaceHead
            title={t('司机档案', 'Drivers')}
            subtitle={t('记录司机可服务的车型、城市与语言，用于入境游包车派单匹配', 'What each driver can serve, used to match the inbound charter orders')}
          />
          <div className="ws-body ws-body-single">
            <Box sx={{ p: 2 }}>
              {error && <Alert severity="error" sx={{ mb: 2 }} onClose={() => setError('')}>{error}</Alert>}
              {notice && <Alert severity="success" sx={{ mb: 2 }} onClose={() => setNotice('')}>{notice}</Alert>}

              <Paper variant="outlined" sx={{ p: 2, mb: 3 }}>
                <Typography variant="h6" sx={{ mb: 2 }}>
                  {form.userId ? t('编辑司机档案', 'Edit the driver profile') : t('新建司机档案', 'New driver profile')}
                </Typography>
                <Stack spacing={2}>
                  <FormControl size="small" fullWidth>
                    <InputLabel id="driver-user-label">{t('司机账号', 'Driver account')}</InputLabel>
                    <Select
                      labelId="driver-user-label"
                      label={t('司机账号', 'Driver account')}
                      value={form.userId}
                      onChange={(e) => setForm({ ...form, userId: e.target.value })}
                    >
                      {candidates.map((c) => (
                        <MenuItem key={c._id} value={c._id}>{c.fullName}{c.phone ? ` (${c.phone})` : ''}</MenuItem>
                      ))}
                    </Select>
                  </FormControl>

                  <Stack direction="row" spacing={2} flexWrap="wrap">
                    <TextField
                      size="small"
                      label={t('驾照类型', 'Licence type')}
                      value={form.licenseType || ''}
                      onChange={(e) => setForm({ ...form, licenseType: e.target.value })}
                      sx={{ minWidth: 200 }}
                    />
                    <TextField
                      size="small"
                      type="number"
                      label={t('司机日薪', 'Driver daily rate')}
                      value={form.dailyRate ?? 0}
                      onChange={(e) => setForm({ ...form, dailyRate: Number(e.target.value) })}
                      sx={{ minWidth: 160 }}
                    />
                    <TextField
                      size="small"
                      type="number"
                      label={t('司机时薪', 'Driver hourly rate')}
                      value={form.hourlyRate ?? 0}
                      onChange={(e) => setForm({ ...form, hourlyRate: Number(e.target.value) })}
                      sx={{ minWidth: 160 }}
                    />
                    <TextField
                      size="small"
                      type="number"
                      label={t('评分', 'Rating')}
                      value={form.rating ?? 5}
                      inputProps={{ min: 0, max: 5, step: 0.1 }}
                      onChange={(e) => setForm({ ...form, rating: Number(e.target.value) })}
                      sx={{ minWidth: 120 }}
                    />
                    <FormControl size="small" sx={{ minWidth: 160 }}>
                      <InputLabel id="driver-status-label">{t('状态', 'Status')}</InputLabel>
                      <Select
                        labelId="driver-status-label"
                        label={t('状态', 'Status')}
                        value={form.status}
                        onChange={(e) => setForm({ ...form, status: e.target.value as bookcarsTypes.DriverStatus })}
                      >
                        {Object.values(bookcarsTypes.DriverStatus).map((s) => (
                          <MenuItem key={s} value={s}>{STATUS_LABEL[s] || s}</MenuItem>
                        ))}
                      </Select>
                    </FormControl>
                  </Stack>

                  <Box>
                    <Typography variant="body2" sx={{ mb: 1 }}>{t('可服务车型', 'Vehicle ranges')}</Typography>
                    <Stack direction="row" spacing={1} flexWrap="wrap">
                      {Object.values(bookcarsTypes.CarRange).map((range) => (
                        <Chip
                          key={range}
                          label={RANGE_LABEL[range] || range}
                          size="small"
                          color={(form.vehicleRanges || []).includes(range) ? 'primary' : 'default'}
                          onClick={() => toggleRange(range)}
                        />
                      ))}
                    </Stack>
                  </Box>

                  <Box>
                    <Typography variant="body2" sx={{ mb: 1 }}>{t('语言能力', 'Languages')}</Typography>
                    <Stack direction="row" spacing={1} flexWrap="wrap">
                      {LANGUAGES.map((lang) => (
                        <Chip
                          key={lang.code}
                          label={lang.label}
                          size="small"
                          color={(form.languages || []).includes(lang.code) ? 'primary' : 'default'}
                          onClick={() => toggleLanguage(lang.code)}
                        />
                      ))}
                    </Stack>
                  </Box>

                  <TextField
                    size="small"
                    label={t('可服务城市（逗号分隔）', 'Cities (comma separated)')}
                    value={(form.cities || []).join(',')}
                    onChange={(e) => setForm({
                      ...form,
                      cities: e.target.value.split(',').map((c) => c.trim()).filter(Boolean),
                    })}
                  />

                  <Stack direction="row" spacing={1}>
                    <Button variant="contained" onClick={handleSubmit}>
                      {t('保存档案', 'Save the profile')}
                    </Button>
                    <Button onClick={() => setForm(emptyForm())}>{t('清空', 'Reset')}</Button>
                  </Stack>
                </Stack>
              </Paper>

              <Typography variant="h6" sx={{ mb: 1 }}>{t('司机列表', 'Driver list')}</Typography>
              {loading && <Typography color="text.secondary">{t('加载中…', 'Loading…')}</Typography>}
              {!loading && drivers.length === 0 && (
                <Typography color="text.secondary">{t('暂无司机档案', 'No driver profile yet')}</Typography>
              )}
              <Stack spacing={1.5}>
                {drivers.map((driver) => (
                  <Paper key={driver._id} variant="outlined" sx={{ p: 2 }}>
                    <Stack direction="row" spacing={2} alignItems="center" justifyContent="space-between" flexWrap="wrap">
                      <Stack spacing={0.5}>
                        <Stack direction="row" spacing={1} alignItems="center">
                          <Typography fontWeight={600}>
                            {typeof driver.user === 'object' && driver.user ? driver.user.fullName : String(driver.user)}
                          </Typography>
                          <Chip
                            size="small"
                            variant="outlined"
                            color={driver.status === bookcarsTypes.DriverStatus.OffDuty ? 'default' : 'success'}
                            label={STATUS_LABEL[driver.status] || driver.status}
                          />
                          <Chip size="small" variant="outlined" label={`★ ${driver.rating}`} />
                        </Stack>
                        <Typography variant="body2" color="text.secondary">
                          {t('驾照', 'Licence')}: {driver.licenseType || '—'}
                        </Typography>
                        <Typography variant="body2" color="text.secondary">
                          {t('语言', 'Languages')}: {(driver.languages || []).join(', ') || '—'}
                        </Typography>
                        <Typography variant="body2" color="text.secondary">
                          {t('可服务车型', 'Ranges')}: {(driver.vehicleRanges || []).map((r) => RANGE_LABEL[r] || r).join(', ') || '—'}
                        </Typography>
                        <Typography variant="body2" color="text.secondary">
                          {t('可服务城市', 'Cities')}: {(driver.cities || []).join(', ') || '—'}
                        </Typography>
                      </Stack>
                      <Stack direction="row" spacing={1}>
                        <Button
                          size="small"
                          onClick={() => setForm({
                            userId: (typeof driver.user === 'object' && driver.user ? driver.user._id : String(driver.user)) || '',
                            licenseType: driver.licenseType || '',
                            languages: driver.languages || [],
                            vehicleRanges: driver.vehicleRanges || [],
                            cities: driver.cities || [],
                            rating: driver.rating ?? 5,
                            status: driver.status,
                            dailyRate: driver.dailyRate ?? 0,
                            hourlyRate: driver.hourlyRate ?? 0,
                          })}
                        >
                          {t('编辑', 'Edit')}
                        </Button>
                        <IconButton onClick={() => handleDelete(driver._id as string)} size="small">
                          <DeleteOutlineIcon fontSize="small" />
                        </IconButton>
                      </Stack>
                    </Stack>
                  </Paper>
                ))}
              </Stack>
            </Box>
          </div>
        </div>
      )}
    </Layout>
  )
}

export default Drivers
