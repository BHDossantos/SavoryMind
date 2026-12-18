module.exports = function (api) {
  api.cache(true);
  // Store-screenshot fixture mode must never reach a store build. Every
  // App Store / Play binary is built by EAS, which sets EAS_BUILD=true, so
  // refuse to bundle at all when both are present.
  // See services/screenshotFixtures.js.
  if (process.env.EAS_BUILD && process.env.EXPO_PUBLIC_SCREENSHOT_FIXTURES) {
    throw new Error(
      'EXPO_PUBLIC_SCREENSHOT_FIXTURES is set inside an EAS build. ' +
      'Screenshot fixture mode is for the store-screenshots workflow only; remove it from the EAS environment.'
    );
  }
  // Always use babel-preset-expo (jest-expo expects it). Skip the
  // reanimated plugin in test mode — it tries to transform worklet
  // syntax that isn't reachable from Node and the plugin can warn
  // noisily in CI without adding any test value.
  const isTest = process.env.NODE_ENV === 'test';
  return {
    presets: ['babel-preset-expo'],
    plugins: isTest ? [] : ['react-native-reanimated/plugin'],
  };
};
