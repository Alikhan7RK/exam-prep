import { HttpInterceptorFn } from '@angular/common/http';

import { API_URL } from './api.service';
import { activeLanguage } from './i18n';

/**
 * Tells the API which language the app is in, so its messages (such as validation
 * errors) come back in English, Russian or Kazakh to match the UI.
 */
export const languageInterceptor: HttpInterceptorFn = (req, next) =>
  req.url.startsWith(API_URL)
    ? next(req.clone({ setHeaders: { 'Accept-Language': activeLanguage() } }))
    : next(req);
