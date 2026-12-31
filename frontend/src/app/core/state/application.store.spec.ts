import { TestBed } from '@angular/core/testing';
import { HttpTestingController } from '@angular/common/http/testing';
import { vi } from 'vitest';
import { makeApplication } from '../../shared/testing/application.fixture';
import { provideApiTesting, TEST_API_URL } from '../../shared/testing/api-testing';
import { ApplicationStore } from './application.store';

describe('ApplicationStore', () => {
  let store: ApplicationStore;
  let http: HttpTestingController;

  beforeEach(() => {
    vi.spyOn(console, 'log').mockImplementation(() => undefined);
    TestBed.configureTestingModule({ providers: provideApiTesting() });
    store = TestBed.inject(ApplicationStore);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => {
    http.verify();
    vi.restoreAllMocks();
  });

  const url = `${TEST_API_URL}/applications/`;

  function load(
    apps = [makeApplication({ id: 1 }), makeApplication({ id: 2, status: 'APPLIED' })],
  ) {
    store.fetchApplications();
    http.expectOne(url).flush(apps);
  }

  describe('fetchApplications', () => {
    it('stores applications and computes saved/interview lists', () => {
      store.fetchApplications();
      expect(store.loading()).toBe(true);
      http
        .expectOne(url)
        .flush([
          makeApplication({ id: 1, status: 'SAVED' }),
          makeApplication({ id: 2, status: 'INTERVIEWED' }),
          makeApplication({ id: 3, status: 'APPLIED' }),
        ]);

      expect(store.applications().length).toBe(3);
      expect(store.savedApplications().map((a) => a.id)).toEqual([1]);
      expect(store.interviewApplications().map((a) => a.id)).toEqual([2]);
      expect(store.loading()).toBe(false);
      expect(store.error()).toBeNull();
    });

    it('sets the error and keeps the list empty on failure', () => {
      // fetchApplications re-throws without an error handler: the error surfaces
      // asynchronously as an unhandled rxjs error (known gap, documented here).
      vi.useFakeTimers();
      try {
        store.fetchApplications();
        http.expectOne(url).flush('', { status: 500, statusText: 'Server Error' });
        expect(() => vi.runAllTimers()).toThrow();
      } finally {
        vi.useRealTimers();
      }
      expect(store.error()).toBe('Failed to fetch applications');
      expect(store.loading()).toBe(false);
      expect(store.applications()).toEqual([]);
    });
  });

  describe('updateApplicationStatus', () => {
    it('replaces the application and recomputes derived lists', () => {
      load();
      let result: unknown;
      store.updateApplicationStatus(1, 'INTERVIEWED').subscribe((r) => (result = r));

      const req = http.expectOne(`${url}1/`);
      expect(req.request.body).toEqual({ status: 'INTERVIEWED' });
      req.flush(makeApplication({ id: 1, status: 'INTERVIEWED' }));

      expect(result).toBeTruthy();
      expect(store.applications().find((a) => a.id === 1)?.status).toBe('INTERVIEWED');
      expect(store.savedApplications()).toEqual([]);
      expect(store.interviewApplications().map((a) => a.id)).toEqual([1]);
      expect(store.loading()).toBe(false);
    });

    it('keeps the list unchanged and sets the error on failure', () => {
      load();
      const before = store.applications();
      let error: unknown;
      store.updateApplicationStatus(1, 'OFFER').subscribe({ error: (e) => (error = e) });
      http.expectOne(`${url}1/`).flush('', { status: 404, statusText: 'Not Found' });

      expect(error).toBeTruthy();
      expect(store.applications()).toBe(before);
      expect(store.error()).toBe('Failed to update application status');
      expect(store.loading()).toBe(false);
    });
  });
});
