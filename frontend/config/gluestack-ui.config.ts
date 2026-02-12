import { config as defaultConfig } from '@gluestack-ui/config';

export const config = {
  ...defaultConfig,
  tokens: {
    ...defaultConfig.tokens,
    colors: {
      ...defaultConfig.tokens.colors,
      // MedTech Quest Custom Colors
      primary: '#8B0000',  // Dark Red/Maroon
      secondary: '#FFD700', // Gold
      danger: '#DC143C',    // Crimson
      success: '#228B22',   // Forest Green
      background: '#FFFFFF',
      text: '#333333',
      border: '#CCCCCC',
    },
  },
};
