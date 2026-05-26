import React from 'react'
import { StatusBar } from 'expo-status-bar'
import { QueryClientProvider } from '@tanstack/react-query'
import { SafeAreaProvider } from 'react-native-safe-area-context'
import { queryClient } from '@/api/client'
import { GatilhoTaticoScreen } from '@/screens/GatilhoTatico'
import { useWebSocket } from '@/hooks/useWebSocket'

function AppInner() {
  useWebSocket()
  return <GatilhoTaticoScreen />
}

export default function App() {
  return (
    <SafeAreaProvider>
      <QueryClientProvider client={queryClient}>
        <StatusBar style="light" backgroundColor="#0b0b0f" />
        <AppInner />
      </QueryClientProvider>
    </SafeAreaProvider>
  )
}
