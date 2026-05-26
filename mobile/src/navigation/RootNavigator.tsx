import React from 'react'
import { createBottomTabNavigator } from '@react-navigation/bottom-tabs'
import { Ionicons } from '@expo/vector-icons'
import { GatilhoTaticoScreen } from '@/screens/GatilhoTatico'
import { useWebSocket } from '@/hooks/useWebSocket'

const Tab = createBottomTabNavigator()

export function RootNavigator() {
  useWebSocket()

  return (
    <Tab.Navigator
      screenOptions={{
        headerShown: false,
        tabBarStyle: {
          backgroundColor: '#111116',
          borderTopColor: '#1e1e28',
          borderTopWidth: 1,
        },
        tabBarActiveTintColor:   '#2dd4bf',
        tabBarInactiveTintColor: '#475569',
        tabBarLabelStyle: { fontSize: 10, fontWeight: '600' },
      }}
    >
      <Tab.Screen
        name="Gatilho"
        component={GatilhoTaticoScreen}
        options={{
          tabBarLabel: 'Gatilho',
          tabBarIcon: ({ color, size }) => (
            <Ionicons name="flash" color={color} size={size} />
          ),
        }}
      />
    </Tab.Navigator>
  )
}
