import { useCallback, useEffect, useState } from 'react'
import * as api from '../api.js'

/** Plans and tasks. Progress is worked out from the tasks, so a tick updates at once. */
export function usePlans() {
  const [plans, setPlans] = useState(null)
  const [tasks, setTasks] = useState([])
  const [error, setError] = useState(null)

  const refresh = useCallback(async () => {
    try {
      const [nextPlans, nextTasks] = await Promise.all([api.listPlans(), api.listTasks()])
      setPlans(nextPlans)
      setTasks(nextTasks)
      setError(null)
    } catch (failure) {
      setError(failure.message)
    }
  }, [])

  useEffect(() => {
    refresh()
  }, [refresh])

  // Run an action, and put things back as the server has them if it fails.
  const attempt = useCallback(
    async (action) => {
      try {
        setError(null)
        await action()
      } catch (failure) {
        setError(failure.message)
        refresh()
      }
    },
    [refresh],
  )

  const changeTask = useCallback(
    (id, changes) =>
      attempt(async () => {
        setTasks((list) => list.map((task) => (task.id === id ? { ...task, ...changes } : task)))
        const saved = await api.updateTask(id, changes)
        setTasks((list) => list.map((task) => (task.id === id ? saved : task)))
      }),
    [attempt],
  )

  const addTask = useCallback(
    (title, planId) =>
      attempt(async () => {
        const created = await api.createTask({ title, plan_id: planId })
        setTasks((list) => [...list, created])
      }),
    [attempt],
  )

  const removeTask = useCallback(
    (id) =>
      attempt(async () => {
        await api.deleteTask(id)
        setTasks((list) => list.filter((task) => task.id !== id))
      }),
    [attempt],
  )

  const removePlan = useCallback(
    (id) =>
      attempt(async () => {
        await api.deletePlan(id)
        setPlans((list) => list.filter((plan) => plan.id !== id))
        setTasks((list) => list.filter((task) => task.plan_id !== id))
      }),
    [attempt],
  )

  return { plans, tasks, error, refresh, changeTask, addTask, removeTask, removePlan }
}
