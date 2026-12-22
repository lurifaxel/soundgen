import sonarjs from 'eslint-plugin-sonarjs';

// Readability limits only, matching the Python side.
export default [
  {
    files: ['*.js', 'src/**/*.js'],
    ignores: ['eslint.config.mjs'],
    languageOptions: { sourceType: 'module', parserOptions: { ecmaFeatures: { jsx: true } } },
    plugins: { sonarjs },
    rules: {
      'sonarjs/cognitive-complexity': ['error', 15],
      'max-lines': ['error', 500],
    },
  },
];
