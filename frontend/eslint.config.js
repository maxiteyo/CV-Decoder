import js from '@eslint/js'
import pluginVue from 'eslint-plugin-vue'

export default [
  { ignores: ['dist/**', 'node_modules/**', '../docs/demo/**'] },
  js.configs.recommended,
  ...pluginVue.configs['flat/recommended'],
  {
    languageOptions: {
      ecmaVersion: 2023,
      sourceType: 'module',
      globals: {
        window: 'readonly',
        document: 'readonly',
        console: 'readonly',
        Blob: 'readonly',
        URL: 'readonly',
        FormData: 'readonly',
        fetch: 'readonly'
      }
    },
    rules: {
      'vue/multi-word-component-names': 'off',
      // Registramos componentes de PrimeVue con nombres como Button/Textarea.
      'vue/no-reserved-component-names': 'off'
    }
  }
]
