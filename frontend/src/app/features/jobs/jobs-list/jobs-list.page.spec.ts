import { TestBed } from '@angular/core/testing';
import { ActivatedRoute, convertToParamMap, provideRouter, Router } from '@angular/router';
import { BehaviorSubject, of } from 'rxjs';
import { describe, expect, it, vi } from 'vitest';
import { JobsStore } from '../../../core/state/jobs.store';
import { JobsListPage } from './jobs-list.page';

function setup(params: Record<string, string>, results: any[] = []) {
  const queryParamMap = new BehaviorSubject(convertToParamMap(params));
  const loadJobs = vi.fn().mockReturnValue(of({ results, has_next: false, has_previous: false }));
  TestBed.configureTestingModule({
    providers: [
      provideRouter([]),
      { provide: JobsStore, useValue: { loadJobs } },
      { provide: ActivatedRoute, useValue: { queryParamMap } },
    ],
  });
  const router = TestBed.inject(Router);
  const navigate = vi.spyOn(router, 'navigate').mockResolvedValue(true);
  const fixture = TestBed.createComponent(JobsListPage);
  fixture.detectChanges();
  return { fixture, loadJobs, navigate, queryParamMap };
}

describe('JobsListPage', () => {
  it('prefills fields and loads with filters from the URL', () => {
    const { fixture, loadJobs } = setup({
      q: 'django',
      status: 'APPLIED',
      min_score: '70',
      page: '2',
    });
    const el: HTMLElement = fixture.nativeElement;
    expect((el.querySelector('#jobs-q') as HTMLInputElement).value).toBe('django');
    expect((el.querySelector('#jobs-status') as HTMLSelectElement).value).toBe('APPLIED');
    expect((el.querySelector('#jobs-score') as HTMLSelectElement).value).toBe('70');
    expect(loadJobs).toHaveBeenCalledWith({
      q: 'django',
      status: 'APPLIED',
      min_score: 70,
      page: 2,
    });
  });

  it('navigates with page reset when a filter changes', () => {
    const { fixture, navigate } = setup({ page: '3' });
    const select = fixture.nativeElement.querySelector('#jobs-status') as HTMLSelectElement;
    select.value = 'OFFER';
    select.dispatchEvent(new Event('change'));
    expect(navigate).toHaveBeenCalledWith(
      [],
      expect.objectContaining({
        queryParams: { status: 'OFFER', page: null },
        queryParamsHandling: 'merge',
      }),
    );
  });

  it('debounces the search input and replaces the URL', () => {
    vi.useFakeTimers();
    try {
      const { fixture, navigate } = setup({});
      const input = fixture.nativeElement.querySelector('#jobs-q') as HTMLInputElement;
      input.value = 'dj';
      input.dispatchEvent(new Event('input'));
      input.value = 'django';
      input.dispatchEvent(new Event('input'));
      expect(navigate).not.toHaveBeenCalled();
      vi.advanceTimersByTime(300);
      expect(navigate).toHaveBeenCalledTimes(1);
      expect(navigate).toHaveBeenCalledWith(
        [],
        expect.objectContaining({ queryParams: { q: 'django', page: null }, replaceUrl: true }),
      );
    } finally {
      vi.useRealTimers();
    }
  });

  it('shows the filtered empty state with a reset button', () => {
    const { fixture, navigate } = setup({ q: 'zzz' });
    const el: HTMLElement = fixture.nativeElement;
    expect(el.textContent).toContain('Aucune offre ne correspond à ces filtres');
    const reset = Array.from(el.querySelectorAll('button')).find((b) =>
      b.textContent?.includes('Réinitialiser les filtres'),
    ) as HTMLButtonElement;
    reset.click();
    expect(navigate).toHaveBeenCalledWith(
      [],
      expect.objectContaining({
        queryParams: { q: null, status: null, min_score: null, page: null },
      }),
    );
  });

  it('shows the plain empty state when there are no filters', () => {
    const { fixture } = setup({});
    expect(fixture.nativeElement.textContent).not.toContain('ne correspond');
    expect(fixture.nativeElement.textContent).toContain('Aucune offre pour le moment');
  });
});
