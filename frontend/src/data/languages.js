export const INDIAN_LANGUAGES = [
  { code: 'en-IN', htmlLang: 'en', label: 'English', nativeLabel: 'English' },
  { code: 'hi-IN', htmlLang: 'hi', label: 'Hindi', nativeLabel: 'हिंदी' },
  { code: 'bn-IN', htmlLang: 'bn', label: 'Bengali', nativeLabel: 'বাংলা' },
  { code: 'ta-IN', htmlLang: 'ta', label: 'Tamil', nativeLabel: 'தமிழ்' },
  { code: 'te-IN', htmlLang: 'te', label: 'Telugu', nativeLabel: 'తెలుగు' },
  { code: 'mr-IN', htmlLang: 'mr', label: 'Marathi', nativeLabel: 'मराठी' },
  { code: 'gu-IN', htmlLang: 'gu', label: 'Gujarati', nativeLabel: 'ગુજરાતી' },
  { code: 'kn-IN', htmlLang: 'kn', label: 'Kannada', nativeLabel: 'ಕನ್ನಡ' },
  { code: 'ml-IN', htmlLang: 'ml', label: 'Malayalam', nativeLabel: 'മലയാളം' },
  { code: 'pa-IN', htmlLang: 'pa', label: 'Punjabi', nativeLabel: 'ਪੰਜਾਬੀ' },
  { code: 'od-IN', htmlLang: 'or', label: 'Odia', nativeLabel: 'ଓଡ଼ିଆ' },
];

export function getLanguageMeta(code) {
  return INDIAN_LANGUAGES.find((lang) => lang.code === code) || INDIAN_LANGUAGES[0];
}
