import { TestBed } from '@angular/core/testing';
import { Router } from '@angular/router';
import { of, throwError } from 'rxjs';
import { vi } from 'vitest';
import { JobsStore } from '../../../core/state/jobs.store';
import { makeJobOffer } from '../../../shared/testing/job.fixture';
import { JobsCreatePage } from './jobs-create.page';

describe('JobsCreatePage', () => {
  const store = { importFromUrl: vi.fn(), createJob: vi.fn() };
  const router = { navigate: vi.fn() };

  async function setup() {
    TestBed.configureTestingModule({
      imports: [JobsCreatePage],
      providers: [{ provide: Router, useValue: router }],
    });
    // The page re-provides JobsStore at component level: override it with a double.
    TestBed.overrideComponent(JobsCreatePage, {
      set: { providers: [{ provide: JobsStore, useValue: store }] },
    });
    const fixture = TestBed.createComponent(JobsCreatePage);
    await fixture.whenStable();
    return fixture;
  }

  async function submitImport(fixture: Awaited<ReturnType<typeof setup>>, url: string) {
    const el = fixture.nativeElement as HTMLElement;
    const input = el.querySelector('#job-import-url') as HTMLInputElement;
    input.value = url;
    input.dispatchEvent(new Event('input'));
    const form = input.closest('form') as HTMLFormElement;
    form.dispatchEvent(new Event('submit'));
    await fixture.whenStable();
  }

  beforeEach(() => {
    vi.clearAllMocks();
    vi.spyOn(console, 'log').mockImplementation(() => undefined);
    vi.spyOn(console, 'error').mockImplementation(() => undefined);
  });

  afterEach(() => vi.restoreAllMocks());

  it('imports a valid URL then navigates to /jobs/:id', async () => {
    store.importFromUrl.mockReturnValue(of(makeJobOffer({ id: 42 })));
    const fixture = await setup();

    await submitImport(fixture, 'https://example.com/job');

    expect(store.importFromUrl).toHaveBeenCalledWith('https://example.com/job');
    expect(router.navigate).toHaveBeenCalledWith(['/jobs', 42]);
  });

  it('does not call the API when the URL is missing', async () => {
    const fixture = await setup();

    await submitImport(fixture, '');

    expect(store.importFromUrl).not.toHaveBeenCalled();
    expect(router.navigate).not.toHaveBeenCalled();
  });

  it('does not navigate when the import fails', async () => {
    store.importFromUrl.mockReturnValue(throwError(() => new Error('boom')));
    const fixture = await setup();

    await submitImport(fixture, 'https://example.com/job');

    expect(store.importFromUrl).toHaveBeenCalled();
    expect(router.navigate).not.toHaveBeenCalled();
  });
});
