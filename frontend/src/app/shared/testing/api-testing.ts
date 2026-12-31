import { provideHttpClient } from '@angular/common/http';
import { provideHttpClientTesting } from '@angular/common/http/testing';
import { API_CONFIG_TOKEN } from '../../core/config/injection-token';

export const TEST_API_URL = 'http://api.test/api';

export function provideApiTesting() {
  return [
    provideHttpClient(),
    provideHttpClientTesting(),
    { provide: API_CONFIG_TOKEN, useValue: { baseApiUrl: TEST_API_URL } },
  ];
}
