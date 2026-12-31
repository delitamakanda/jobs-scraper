import { TestBed } from '@angular/core/testing';
import { ActivatedRoute, convertToParamMap } from '@angular/router';
import { of, throwError } from 'rxjs';
import { vi } from 'vitest';
import { JobsStore } from '../../../core/state/jobs.store';
import { makeJobOffer } from '../../../shared/testing/job.fixture';
import { JobsDetailPage } from './jobs-detail.page';

describe('JobsDetailPage', () => {
  const store = { getJob: vi.fn(), analyzeJob: vi.fn(), matchJob: vi.fn() };

  async function setup() {
    TestBed.configureTestingModule({
      imports: [JobsDetailPage],
      providers: [
        { provide: ActivatedRoute, useValue: { paramMap: of(convertToParamMap({ id: '10' })) } },
      ],
    });
    TestBed.overrideComponent(JobsDetailPage, {
      set: { providers: [{ provide: JobsStore, useValue: store }] },
    });
    const fixture = TestBed.createComponent(JobsDetailPage);
    await fixture.whenStable();
    return fixture;
  }

  function button(fixture: { nativeElement: unknown }, label: string): HTMLButtonElement {
    const buttons = Array.from(
      (fixture.nativeElement as HTMLElement).querySelectorAll('button'),
    ) as HTMLButtonElement[];
    return buttons.find((b) => b.textContent?.trim() === label)!;
  }

  beforeEach(() => {
    vi.resetAllMocks();
    vi.spyOn(console, 'log').mockImplementation(() => undefined);
    vi.spyOn(console, 'error').mockImplementation(() => undefined);
  });

  afterEach(() => vi.restoreAllMocks());

  it('loads and displays the job', async () => {
    store.getJob.mockReturnValue(of(makeJobOffer()));
    const fixture = await setup();

    expect(store.getJob).toHaveBeenCalledWith(10);
    const text = (fixture.nativeElement as HTMLElement).textContent!;
    expect(text).toContain('Dev Angular');
    expect(text).toContain('ACME');
    expect(text).toContain('Résumé de test');
  });

  it('calls analyze and match from the buttons', async () => {
    store.getJob.mockReturnValue(of(makeJobOffer()));
    store.analyzeJob.mockReturnValue(of({ message: 'ok', analysis: {}, job: makeJobOffer() }));
    store.matchJob.mockReturnValue(of({ message: 'ok', matches: {} }));
    const fixture = await setup();

    button(fixture, 'Analyser').click();
    expect(store.analyzeJob).toHaveBeenCalledWith(10);

    button(fixture, 'Matcher').click();
    expect(store.matchJob).toHaveBeenCalledWith(10);
  });

  it('does not throw when analyze fails', async () => {
    store.getJob.mockReturnValue(of(makeJobOffer()));
    store.analyzeJob.mockReturnValue(throwError(() => new Error('500')));
    const fixture = await setup();

    expect(() => button(fixture, 'Analyser').click()).not.toThrow();
    expect(console.error).toHaveBeenCalled();
  });

  it('renders no job content when the store yields no job', async () => {
    store.getJob.mockReturnValue(of(null));
    const fixture = await setup();
    expect((fixture.nativeElement as HTMLElement).querySelector('h1')).toBeNull();
  });
});
