import { TestBed } from '@angular/core/testing';
import { HttpTestingController } from '@angular/common/http/testing';
import { vi } from 'vitest';
import { makeJobOffer } from '../../shared/testing/job.fixture';
import { provideApiTesting, TEST_API_URL } from '../../shared/testing/api-testing';
import { JobsStore } from './jobs.store';

describe('JobsStore', () => {
  let store: JobsStore;
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({ providers: provideApiTesting() });
    store = TestBed.inject(JobsStore);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  const serverError = { status: 500, statusText: 'Server Error' };

  describe('importFromUrl', () => {
    it('adds the job, selects it and resets loading', () => {
      const job = makeJobOffer({ id: 5 });
      let result: unknown;
      store.importFromUrl('https://example.com/j').subscribe((r) => (result = r));
      expect(store.loading()).toBe(true);

      http.expectOne(`${TEST_API_URL}/jobs/import-url/`).flush(job);

      expect(result).toEqual(job);
      expect(store.jobs()).toEqual([job]);
      expect(store.selectedJob()).toEqual(job);
      expect(store.loading()).toBe(false);
      expect(store.error()).toBeNull();
    });

    it('sets the error, resets loading, keeps lists and propagates the error', () => {
      let error: unknown;
      store.importFromUrl('https://example.com/j').subscribe({ error: (e) => (error = e) });

      http
        .expectOne(`${TEST_API_URL}/jobs/import-url/`)
        .flush('', { status: 400, statusText: 'Bad Request' });

      expect(error).toBeTruthy();
      expect(store.error()).toBe('Failed to import job');
      expect(store.loading()).toBe(false);
      expect(store.jobs()).toEqual([]);
      expect(store.selectedJob()).toBeNull();
    });
  });

  describe('getJob', () => {
    it('selects the loaded job', () => {
      const job = makeJobOffer({ id: 7 });
      store.getJob(7).subscribe();
      http.expectOne(`${TEST_API_URL}/jobs/7/`).flush(job);
      expect(store.selectedJob()).toEqual(job);
      expect(store.loading()).toBe(false);
    });

    it('sets the error on 404', () => {
      let error: unknown;
      store.getJob(7).subscribe({ error: (e) => (error = e) });
      http.expectOne(`${TEST_API_URL}/jobs/7/`).flush('', { status: 404, statusText: 'Not Found' });
      expect(error).toBeTruthy();
      expect(store.error()).toBe('Failed to load job');
      expect(store.loading()).toBe(false);
      expect(store.selectedJob()).toBeNull();
    });
  });

  describe('analyzeJob', () => {
    it('returns the response and resets loading', () => {
      const response = { message: 'ok', analysis: {}, job: makeJobOffer() };
      let result: unknown;
      store.analyzeJob(10).subscribe((r) => (result = r));
      expect(store.loading()).toBe(true);
      http.expectOne(`${TEST_API_URL}/jobs/10/analyze/`).flush(response);
      expect(result).toEqual(response);
      expect(store.loading()).toBe(false);
      expect(store.error()).toBeNull();
    });

    it('sets the error on failure', () => {
      let error: unknown;
      store.analyzeJob(10).subscribe({ error: (e) => (error = e) });
      http.expectOne(`${TEST_API_URL}/jobs/10/analyze/`).flush('', serverError);
      expect(error).toBeTruthy();
      expect(store.error()).toBe('Failed to analyze job');
      expect(store.loading()).toBe(false);
    });
  });

  describe('matchJob', () => {
    it('returns the response and resets loading', () => {
      const response = { message: 'ok', matches: {} };
      let result: unknown;
      store.matchJob(10).subscribe((r) => (result = r));
      http.expectOne(`${TEST_API_URL}/jobs/10/match/`).flush(response);
      expect(result).toEqual(response);
      expect(store.loading()).toBe(false);
    });

    it('sets the error on failure', () => {
      let error: unknown;
      store.matchJob(10).subscribe({ error: (e) => (error = e) });
      http.expectOne(`${TEST_API_URL}/jobs/10/match/`).flush('', serverError);
      expect(error).toBeTruthy();
      expect(store.error()).toBe('Failed to match job');
      expect(store.loading()).toBe(false);
    });
  });

  it('is a root singleton', () => {
    expect(TestBed.inject(JobsStore)).toBe(store);
    vi.restoreAllMocks();
  });
});
