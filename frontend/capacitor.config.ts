import type { CapacitorConfig } from '@capacitor/cli';

const config: CapacitorConfig = {
  appId: 'in.sehatsaathi.app',
  appName: 'Sehat Saathi',
  webDir: 'out',
  android: { adjustMarginsForEdgeToEdge: 'auto' },
  plugins: {
    StatusBar: { overlaysWebView: false, backgroundColor: '#FFFFFF', style: 'LIGHT' }
  }
};

export default config;

