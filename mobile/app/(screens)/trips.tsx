import React, { useCallback, useEffect, useState } from 'react'
import { Alert, Modal, Pressable, ScrollView, StyleSheet, Text, TextInput, View } from 'react-native'
import { useIsFocused } from 'expo-router'
import * as Location from 'expo-location'
import * as bookcarsTypes from ':bookcars-types'

import * as DispatchService from '@/services/DispatchService'
import * as UserService from '@/services/UserService'
import i18n from '@/lang/i18n'
import * as env from '@/config/env.config'
import Layout from '@/components/Layout'
import Button from '@/components/Button'
import Indicator from '@/components/Indicator'
import { colors, radii, shadow } from '@/theme'

const NEXT_ACTION: Partial<Record<bookcarsTypes.DispatchStatus, bookcarsTypes.DriverAction>> = {
  [bookcarsTypes.DispatchStatus.Dispatched]: bookcarsTypes.DriverAction.Accept,
  [bookcarsTypes.DispatchStatus.Accepted]: bookcarsTypes.DriverAction.Arrive,
  [bookcarsTypes.DispatchStatus.Arrived]: bookcarsTypes.DriverAction.Start,
  [bookcarsTypes.DispatchStatus.InTrip]: bookcarsTypes.DriverAction.Complete,
}

const ACTION_LABEL: Record<bookcarsTypes.DriverAction, string> = {
  [bookcarsTypes.DriverAction.Accept]: '接受任务',
  [bookcarsTypes.DriverAction.Arrive]: '已到达',
  [bookcarsTypes.DriverAction.Start]: '开始行程',
  [bookcarsTypes.DriverAction.Complete]: '完成行程',
  [bookcarsTypes.DriverAction.Cancel]: '取消行程',
}

const STATUS_LABEL: Record<string, string> = {
  [bookcarsTypes.DispatchStatus.Requested]: '待派车',
  [bookcarsTypes.DispatchStatus.Dispatched]: '待接单',
  [bookcarsTypes.DispatchStatus.Accepted]: '已接单',
  [bookcarsTypes.DispatchStatus.Arrived]: '已到达',
  [bookcarsTypes.DispatchStatus.InTrip]: '行程中',
  [bookcarsTypes.DispatchStatus.Completed]: '已完成',
  [bookcarsTypes.DispatchStatus.Cancelled]: '已取消',
}

const SERVICE_LABEL: Record<string, string> = {
  [bookcarsTypes.CharterServiceType.AirportTransfer]: '接送机',
  [bookcarsTypes.CharterServiceType.Hourly]: '小时包车',
  [bookcarsTypes.CharterServiceType.Daily]: '日包车',
  [bookcarsTypes.CharterServiceType.MultiDay]: '多日包车',
  [bookcarsTypes.CharterServiceType.Tour]: '包车游览',
}

const STATUS_COLOR: Record<string, string> = {
  [bookcarsTypes.DispatchStatus.Requested]: colors.inkMuted,
  [bookcarsTypes.DispatchStatus.Dispatched]: colors.accent,
  [bookcarsTypes.DispatchStatus.Accepted]: colors.accent,
  [bookcarsTypes.DispatchStatus.Arrived]: colors.warning,
  [bookcarsTypes.DispatchStatus.InTrip]: colors.warning,
  [bookcarsTypes.DispatchStatus.Completed]: colors.success,
  [bookcarsTypes.DispatchStatus.Cancelled]: colors.danger,
}

const carName = (booking: bookcarsTypes.Booking) => {
  const car = booking.car
  return typeof car === 'object' && car ? car.name : ''
}

const formatPoint = (point?: bookcarsTypes.GeoPoint) => {
  if (!point) {
    return '—'
  }
  return point.address || `${point.latitude.toFixed(5)}, ${point.longitude.toFixed(5)}`
}

const formatTime = (value?: Date | string) => {
  if (!value) {
    return '—'
  }
  return new Date(value).toLocaleString()
}

/**
 * Read the current position of the device. The permission is requested lazily
 * so the driver is only asked for it when a trip action needs it.
 */
const getPosition = async (): Promise<{ latitude: number, longitude: number } | null> => {
  try {
    const { status } = await Location.requestForegroundPermissionsAsync()

    if (status !== 'granted') {
      return null
    }

    const pos = await Location.getCurrentPositionAsync({ accuracy: Location.Accuracy.High })
    return { latitude: pos.coords.latitude, longitude: pos.coords.longitude }
  } catch {
    return null
  }
}

const TripsScreen = () => {
  const isFocused = useIsFocused()

  const [user, setUser] = useState<bookcarsTypes.User>()
  const [trips, setTrips] = useState<bookcarsTypes.Booking[]>([])
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')
  const [odometerTrip, setOdometerTrip] = useState<bookcarsTypes.Booking>()
  const [odometer, setOdometer] = useState('')

  const _init = useCallback(async () => {
    try {
      setLoading(true)
      const currentUser = await UserService.getCurrentUser()

      if (!currentUser?._id) {
        await UserService.signout(false, true)
        return
      }

      const _user = await UserService.getUser(currentUser._id)

      if (!_user?._id) {
        await UserService.signout(false, true)
        return
      }

      i18n.locale = _user.language || env.DEFAULT_LANGUAGE
      setUser(_user)

      const result = await DispatchService.getTrips(1, 50)
      setTrips(result?.rows || [])
    } catch (err) {
      console.warn(err)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    if (isFocused) {
      _init()
    }
  }, [isFocused, _init])

  const handleAction = async (booking: bookcarsTypes.Booking, action: bookcarsTypes.DriverAction) => {
    const bookingId = booking._id as string

    if (action === bookcarsTypes.DriverAction.Cancel) {
      Alert.alert('取消行程', '确定要取消这个行程吗？', [
        { text: '再想想', style: 'cancel' },
        {
          text: '取消行程',
          style: 'destructive',
          onPress: () => runAction(bookingId, action),
        },
      ])
      return
    }

    // The end odometer reading is asked for in a modal: the mileage of the
    // trip is derived from it.
    if (action === bookcarsTypes.DriverAction.Complete) {
      setOdometer('')
      setOdometerTrip(booking)
      return
    }

    await runAction(bookingId, action)
  }

  const confirmComplete = async () => {
    const booking = odometerTrip

    if (!booking) {
      return
    }

    const parsed = Number.parseFloat(odometer)
    const value = odometer.trim().length > 0 && !Number.isNaN(parsed) ? parsed : undefined

    setOdometerTrip(undefined)
    await runAction(booking._id as string, bookcarsTypes.DriverAction.Complete, value)
  }

  const runAction = async (bookingId: string, action: bookcarsTypes.DriverAction, odometerValue?: number) => {
    try {
      setBusy(true)
      setMessage('')

      const pos = await getPosition()

      await DispatchService.action({
        bookingId,
        action,
        latitude: pos?.latitude,
        longitude: pos?.longitude,
        odometer: odometerValue,
      })

      setMessage(ACTION_LABEL[action])
      await _init()
    } catch (err) {
      Alert.alert('操作失败', (err as Error)?.message || '请稍后重试')
    } finally {
      setBusy(false)
    }
  }

  const handleLocate = async (booking: bookcarsTypes.Booking) => {
    try {
      setBusy(true)
      const pos = await getPosition()

      if (!pos) {
        Alert.alert('无法定位', '请授予定位权限后重试')
        return
      }

      await DispatchService.updateLocation({
        bookingId: booking._id as string,
        latitude: pos.latitude,
        longitude: pos.longitude,
      })

      setMessage('位置已上报')
      await _init()
    } catch (err) {
      Alert.alert('上报失败', (err as Error)?.message || '请稍后重试')
    } finally {
      setBusy(false)
    }
  }

  return (
    <Layout onLoad={setUser} strict title={undefined} style={styles.page}>
      {loading && <Indicator />}
      {!loading && user && (
        <ScrollView contentContainerStyle={styles.content}>
          <Text style={styles.title}>我的用车行程</Text>
          <Text style={styles.subtitle}>查看指派给你的任务，或跟踪自己发起的用车</Text>

          {message.length > 0 && (
            <View style={styles.notice}>
              <Text style={styles.noticeText}>{message}</Text>
            </View>
          )}

          {trips.length === 0 && (
            <View style={styles.empty}>
              <Text style={styles.emptyText}>暂无行程</Text>
            </View>
          )}

          {trips.map((booking) => {
            const status = booking.dispatch?.status || bookcarsTypes.DispatchStatus.Requested
            const next = NEXT_ACTION[status]
            const driver = booking.dispatch?.driver
            const driverId = typeof driver === 'object' && driver ? driver._id : driver
            const isAssignedDriver = !!driverId && driverId === user?._id

            return (
              <View key={booking._id} style={styles.card}>
                <View style={styles.cardHead}>
                  <View style={[styles.badge, { backgroundColor: STATUS_COLOR[status] || colors.inkMuted }]}>
                    <Text style={styles.badgeText}>{STATUS_LABEL[status] || status}</Text>
                  </View>
                  <Text style={styles.carName}>{carName(booking) || '车辆'}</Text>
                  {isAssignedDriver && (
                    <View style={styles.tag}>
                      <Text style={styles.tagText}>我是司机</Text>
                    </View>
                  )}
                  {booking.dispatch?.serviceType && (
                    <View style={[styles.tag, styles.serviceTag]}>
                      <Text style={styles.serviceTagText}>
                        {SERVICE_LABEL[booking.dispatch.serviceType] || booking.dispatch.serviceType}
                      </Text>
                    </View>
                  )}
                </View>

                <Text style={styles.line}>起点：{formatPoint(booking.dispatch?.origin)}</Text>
                <Text style={styles.line}>终点：{formatPoint(booking.dispatch?.destination)}</Text>
                {(booking.dispatch?.passengers || booking.dispatch?.luggage || booking.dispatch?.childSeat) && (
                  <Text style={styles.line}>
                    乘客：{booking.dispatch.passengers ?? '—'} · 行李：{booking.dispatch.luggage ?? '—'}
                    {booking.dispatch.childSeat ? ' · 需儿童座椅' : ''}
                  </Text>
                )}
                {booking.dispatch?.notes ? <Text style={styles.line}>备注：{booking.dispatch.notes}</Text> : null}
                <Text style={styles.line}>
                  时间：{formatTime(booking.from)} → {formatTime(booking.to)}
                </Text>

                {typeof booking.dispatch?.mileage === 'number' && (
                  <Text style={styles.line}>里程：{booking.dispatch.mileage} km</Text>
                )}

                {typeof booking.dispatch?.fare === 'number' && (
                  <Text style={styles.line}>内部费用：{booking.dispatch.fare}</Text>
                )}

                {isAssignedDriver && (
                  <View style={styles.actions}>
                    {next && (
                      <Button
                        size="small"
                        label={ACTION_LABEL[next]}
                        style={styles.actionButton}
                        onPress={() => handleAction(booking, next)}
                      />
                    )}

                    {status !== bookcarsTypes.DispatchStatus.Completed && status !== bookcarsTypes.DispatchStatus.Cancelled && (
                      <Pressable
                        style={[styles.actionButton, styles.cancelButton]}
                        disabled={busy}
                        onPress={() => handleAction(booking, bookcarsTypes.DriverAction.Cancel)}
                      >
                        <Text style={styles.cancelText}>{ACTION_LABEL[bookcarsTypes.DriverAction.Cancel]}</Text>
                      </Pressable>
                    )}

                    <Pressable
                      style={[styles.actionButton, styles.locateButton]}
                      disabled={busy}
                      onPress={() => handleLocate(booking)}
                    >
                      <Text style={styles.locateText}>上报定位</Text>
                    </Pressable>
                  </View>
                )}
              </View>
            )
          })}
        </ScrollView>
      )}

      <Modal
        visible={!!odometerTrip}
        transparent
        animationType="fade"
        onRequestClose={() => setOdometerTrip(undefined)}
      >
        <View style={styles.modalBackdrop}>
          <View style={styles.modalCard}>
            <Text style={styles.modalTitle}>结束里程</Text>
            <Text style={styles.modalText}>请输入结束时的里程表读数（可留空）</Text>
            <TextInput
              style={styles.modalInput}
              value={odometer}
              onChangeText={setOdometer}
              placeholder="例如 12345"
              placeholderTextColor={colors.inkMuted}
              keyboardType="numeric"
              autoFocus
            />
            <View style={styles.modalActions}>
              <Pressable
                style={[styles.actionButton, styles.locateButton]}
                onPress={() => setOdometerTrip(undefined)}
              >
                <Text style={styles.locateText}>取消</Text>
              </Pressable>
              <Button
                size="small"
                label="完成行程"
                style={styles.actionButton}
                onPress={confirmComplete}
              />
            </View>
          </View>
        </View>
      </Modal>
    </Layout>
  )
}

const styles = StyleSheet.create({
  page: {
    flex: 1,
    backgroundColor: colors.canvas,
  },
  content: {
    padding: 16,
    paddingBottom: 40,
  },
  title: {
    fontSize: 26,
    fontWeight: '700',
    color: colors.ink,
  },
  subtitle: {
    fontSize: 14,
    color: colors.inkSoft,
    marginTop: 4,
    marginBottom: 16,
  },
  notice: {
    backgroundColor: colors.brandLight,
    borderRadius: radii.md,
    padding: 12,
    marginBottom: 12,
  },
  noticeText: {
    color: colors.brand,
    fontSize: 14,
  },
  empty: {
    backgroundColor: colors.surface,
    borderRadius: radii.md,
    padding: 24,
    alignItems: 'center',
  },
  emptyText: {
    color: colors.inkMuted,
    fontSize: 14,
  },
  card: {
    backgroundColor: colors.surface,
    borderRadius: radii.md,
    padding: 16,
    marginBottom: 12,
    ...shadow.soft,
  },
  cardHead: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: 10,
  },
  badge: {
    borderRadius: radii.pill,
    paddingHorizontal: 10,
    paddingVertical: 3,
    marginRight: 8,
  },
  badgeText: {
    color: '#fff',
    fontSize: 12,
    fontWeight: '600',
  },
  carName: {
    fontSize: 16,
    fontWeight: '600',
    color: colors.ink,
    flex: 1,
  },
  tag: {
    borderRadius: radii.pill,
    borderWidth: 1,
    borderColor: colors.line,
    paddingHorizontal: 8,
    paddingVertical: 2,
  },
  tagText: {
    fontSize: 12,
    color: colors.inkSoft,
  },
  serviceTag: {
    backgroundColor: colors.brandLight,
    borderColor: colors.brand,
  },
  serviceTagText: {
    fontSize: 12,
    color: colors.brand,
    fontWeight: '600',
  },
  line: {
    fontSize: 14,
    color: colors.inkSoft,
    marginBottom: 4,
  },
  actions: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    marginTop: 12,
    gap: 8,
  },
  actionButton: {
    height: 40,
    borderRadius: radii.sm,
    paddingHorizontal: 16,
    alignItems: 'center',
    justifyContent: 'center',
  },
  cancelButton: {
    backgroundColor: 'transparent',
    borderWidth: 1,
    borderColor: colors.danger,
  },
  cancelText: {
    color: colors.danger,
    fontSize: 14,
    fontWeight: '600',
  },
  locateButton: {
    backgroundColor: 'transparent',
    borderWidth: 1,
    borderColor: colors.line,
  },
  locateText: {
    color: colors.inkSoft,
    fontSize: 14,
    fontWeight: '600',
  },
  modalBackdrop: {
    flex: 1,
    backgroundColor: 'rgba(25, 51, 41, 0.45)',
    alignItems: 'center',
    justifyContent: 'center',
    padding: 24,
  },
  modalCard: {
    width: '100%',
    maxWidth: 420,
    backgroundColor: colors.surface,
    borderRadius: radii.lg,
    padding: 20,
  },
  modalTitle: {
    fontSize: 18,
    fontWeight: '700',
    color: colors.ink,
    marginBottom: 4,
  },
  modalText: {
    fontSize: 14,
    color: colors.inkSoft,
    marginBottom: 12,
  },
  modalInput: {
    borderWidth: 1,
    borderColor: colors.line,
    borderRadius: radii.sm,
    paddingHorizontal: 12,
    height: 46,
    fontSize: 16,
    color: colors.ink,
    marginBottom: 16,
  },
  modalActions: {
    flexDirection: 'row',
    justifyContent: 'flex-end',
    gap: 10,
  },
})

export default TripsScreen
