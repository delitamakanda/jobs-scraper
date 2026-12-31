import { TestBed } from '@angular/core/testing';
import { HttpTestingController } from '@angular/common/http/testing';
import { makeJobOffer } from '../../shared/testing/job.fixture';
import { provideApiTesting, TEST_API_URL } from '../../shared/testing/api-testing';
import { JobsApi } from './jobs.api';

describe('JobsApi', () => {
  let api: JobsApi;
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({ providers: provideApiTesting() });
    api = TestBed.inject(JobsApi);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('imports an offer with POST jobs/import-url/ and { url }', () => {
    const job = makeJobOffer();
    let result: unknown;
    api.importFromUrl('https://example.com/job').subscribe((r) => (result = r));

    const req = http.expectOne(`${TEST_API_URL}/jobs/import-url/`);
    expect(req.request.method).toBe('POST');
    expect(req.request.body).toEqual({ url: 'https://example.com/job' });
    req.flush(job);
    expect(result).toEqual(job);
  });

  it('loads an offer with GET jobs/:id/', () => {
    api.getJob(10).subscribe();
    const req = http.expectOne(`${TEST_API_URL}/jobs/10/`);
    expect(req.request.method).toBe('GET');
    req.flush(makeJobOffer());
  });

  it('analyzes an offer with POST jobs/:id/analyze/', () => {
    api.analyzeJob(10).subscribe();
    const req = http.expectOne(`${TEST_API_URL}/jobs/10/analyze/`);
    expect(req.request.method).toBe('POST');
    expect(req.request.body).toEqual({});
    req.flush({ message: 'ok', analysis: {}, job: makeJobOffer() });
  });

  it('matches an offer with POST jobs/:id/match/', () => {
    api.matchJob(10).subscribe();
    const req = http.expectOne(`${TEST_API_URL}/jobs/10/match/`);
    expect(req.request.method).toBe('POST');
    expect(req.request.body).toEqual({});
    req.flush({ message: 'ok', matches: {} });
  });
});
