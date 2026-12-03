const PUBLIC = ['/login', '/forgot', '/reset']

export default defineNuxtRouteMiddleware(async (to) => {
  const { player, loaded, refresh } = useAuth()
  const setup = useSetup()
  if (!setup.status.value) await setup.load()
  if (!loaded.value) await refresh()
  const open = PUBLIC.includes(to.path)
  if (!player.value && !open) return navigateTo('/login')
  if (player.value && open && to.path !== '/reset') return navigateTo('/')
})
