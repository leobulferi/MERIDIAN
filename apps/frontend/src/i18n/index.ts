import i18n from 'i18next'
import { initReactI18next } from 'react-i18next'

import common_en from './locales/en/common.json'
import common_it from './locales/it/common.json'

export const LANGUAGE_STORAGE_KEY = 'meridian-language'

function readCachedLanguage(): string | null {
  if (typeof window === 'undefined') return null
  return window.localStorage.getItem(LANGUAGE_STORAGE_KEY)
}

void i18n.use(initReactI18next).init({
  resources: {
    it: { common: common_it },
    en: { common: common_en },
  },
  lng: readCachedLanguage() === 'en' ? 'en' : 'it',
  fallbackLng: 'it',
  defaultNS: 'common',
  interpolation: { escapeValue: false },
  // Resources are bundled synchronously (no lazy backend), so no Suspense boundary needed.
  react: { useSuspense: false },
})

i18n.on('languageChanged', (lng) => {
  if (typeof window !== 'undefined') {
    window.localStorage.setItem(LANGUAGE_STORAGE_KEY, lng)
  }
  document.documentElement.lang = lng
})

export default i18n
