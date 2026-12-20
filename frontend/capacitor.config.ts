import type { CapacitorConfig } from '@capacitor/cli';

const config: CapacitorConfig = {
  appId: 'in.sehatsaathi.app',
  appName: 'Sehat Saathi',
  webDir: 'out',
  android: { adjustMarginsForEdgeToEdge: 'auto' },
  plugins: {
    StatusBar: { overlaysWebView: false, backgroundColor: '#0F766E', style: 'DARK' }
  }
};

export default config;

