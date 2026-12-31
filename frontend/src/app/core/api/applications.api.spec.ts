import { TestBed } from '@angular/core/testing';
import { HttpTestingController } from '@angular/common/http/testing';
import { makeApplication } from '../../shared/testing/application.fixture';
import { provideApiTesting, TEST_API_URL } from '../../shared/testing/api-testing';
import { Application } from '../../shared/models/application.model';
import { ApplicationsApi } from './applications.api';

describe('ApplicationsApi', () => {
  let api: ApplicationsApi;
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({ providers: provideApiTesting() });
    api = TestBed.inject(ApplicationsApi);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('lists applications with GET applications/', () => {
    let result: Application[] = [];
    api.getApplications().subscribe((r) => (result = r));
    const req = http.expectOne(`${TEST_API_URL}/applications/`);
    expect(req.request.method).toBe('GET');
    req.flush([makeApplication()]);
    expect(result.length).toBe(1);
  });

  it('updates an application with PUT applications/:id/ and the body', () => {
    api.updateApplication(1, { status: 'APPLIED' } as Application).subscribe();
    const req = http.expectOne(`${TEST_API_URL}/applications/1/`);
    expect(req.request.method).toBe('PUT');
    expect(req.request.body).toEqual({ status: 'APPLIED' });
    req.flush(makeApplication({ status: 'APPLIED' }));
  });
});
