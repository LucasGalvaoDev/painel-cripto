import { ExpoConfig } from 'expo/config'

const config: ExpoConfig = {
  name: 'Cripto Painel',
  slug: 'cripto-painel',
  version: '1.0.0',
  orientation: 'portrait',
  scheme: 'cripto-painel',
  userInterfaceStyle: 'dark',
  backgroundColor: '#0b0b0f',
  android: {
    package: 'com.criptopainel.app',
  },
  ios: {
    bundleIdentifier: 'com.criptopainel.app',
    supportsTablet: false,
  },
  plugins: [],
}

export default config
