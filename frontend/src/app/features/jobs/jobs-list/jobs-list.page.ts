import { DatePipe } from '@angular/common';
import { Component, DestroyRef, inject } from '@angular/core';
import { takeUntilDestroyed, toSignal } from '@angular/core/rxjs-interop';
import { FormControl, ReactiveFormsModule } from '@angular/forms';
import { ActivatedRoute, ParamMap, Router, RouterLink } from '@angular/router';
import {
  BehaviorSubject,
  catchError,
  combineLatest,
  debounceTime,
  distinctUntilChanged,
  map,
  of,
  startWith,
  switchMap,
} from 'rxjs';
import { JobsStore } from '../../../core/state/jobs.store';
import { ApplicationStatus } from '../../../shared/models/application.model';
import { JobsFilters, JobsPage } from '../../../shared/models/job.model';

const STATUSES: ApplicationStatus[] = ['SAVED', 'APPLIED', 'INTERVIEWED', 'REJECTED', 'OFFER'];
const SCORE_THRESHOLDS = [50, 70, 80];

function filtersFromParams(params: ParamMap): JobsFilters {
  const filters: JobsFilters = {};
  const q = params.get('q')?.trim();
  if (q) filters.q = q;
  const status = params.get('status') as ApplicationStatus | null;
  if (status && STATUSES.includes(status)) filters.status = status;
  const minScore = Number(params.get('min_score'));
  if (params.get('min_score') && Number.isInteger(minScore) && minScore >= 0 && minScore <= 100) {
    filters.min_score = minScore;
  }
  const page = Number(params.get('page'));
  if (Number.isInteger(page) && page > 1) filters.page = page;
  return filters;
}

@Component({
  selector: 'app-jobs-list',
  imports: [RouterLink, DatePipe, ReactiveFormsModule],
  templateUrl: './jobs-list.page.html',
  styleUrls: ['./jobs-list.page.css'],
})
export class JobsListPage {
  private readonly store = inject(JobsStore);
  private readonly route = inject(ActivatedRoute);
  private readonly router = inject(Router);
  private readonly destroyRef = inject(DestroyRef);
  private readonly refresh$ = new BehaviorSubject<void>(undefined);

  protected readonly statuses: { value: ApplicationStatus; label: string }[] = [
    { value: 'SAVED', label: 'Saved' },
    { value: 'APPLIED', label: 'Applied' },
    { value: 'INTERVIEWED', label: 'Interviewed' },
    { value: 'REJECTED', label: 'Rejected' },
    { value: 'OFFER', label: 'Offer' },
  ];
  protected readonly thresholds = SCORE_THRESHOLDS;

  protected readonly qControl = new FormControl('', { nonNullable: true });
  protected readonly statusControl = new FormControl('', { nonNullable: true });
  protected readonly scoreControl = new FormControl('', { nonNullable: true });

  private readonly filters$ = this.route.queryParamMap.pipe(map(filtersFromParams));
  protected readonly filters = toSignal(this.filters$, { initialValue: {} as JobsFilters });

  protected readonly page = toSignal(
    combineLatest([this.filters$, this.refresh$]).pipe(
      switchMap(([filters]) =>
        this.store.loadJobs(filters).pipe(
          map((result): JobsPage | null => result),
          startWith(null),
          catchError(() => of({ results: [], has_next: false, has_previous: false })),
        ),
      ),
    ),
    { initialValue: null },
  );

  constructor() {
    // URL -> fields (initial load, reset, back/forward).
    this.filters$.pipe(takeUntilDestroyed(this.destroyRef)).subscribe((f) => {
      this.qControl.setValue(f.q ?? '', { emitEvent: false });
      this.statusControl.setValue(f.status ?? '', { emitEvent: false });
      this.scoreControl.setValue(f.min_score !== undefined ? String(f.min_score) : '', {
        emitEvent: false,
      });
    });

    // Fields -> URL.
    this.qControl.valueChanges
      .pipe(debounceTime(300), distinctUntilChanged(), takeUntilDestroyed(this.destroyRef))
      .subscribe((q) => this.updateFilters({ q: q.trim() || null }, true));
    this.statusControl.valueChanges
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe((status) => this.updateFilters({ status: status || null }));
    this.scoreControl.valueChanges
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe((score) => this.updateFilters({ min_score: score || null }));
  }

  protected hasActiveFilters(): boolean {
    const f = this.filters();
    return f.q !== undefined || f.status !== undefined || f.min_score !== undefined;
  }

  protected resetFilters() {
    this.router.navigate([], {
      relativeTo: this.route,
      queryParams: { q: null, status: null, min_score: null, page: null },
      queryParamsHandling: 'merge',
    });
  }

  protected goToPage(delta: number) {
    const next = (this.filters().page ?? 1) + delta;
    this.router.navigate([], {
      relativeTo: this.route,
      queryParams: { page: next > 1 ? next : null },
      queryParamsHandling: 'merge',
    });
  }

  private updateFilters(changes: Record<string, string | null>, replaceUrl = false) {
    this.router.navigate([], {
      relativeTo: this.route,
      queryParams: { ...changes, page: null },
      queryParamsHandling: 'merge',
      replaceUrl,
    });
  }

  deleteJob(id: number) {
    if (confirm('Are you sure you want to delete this job?')) {
      this.store.deleteJob(id).subscribe({
        next: () => {
          alert('Job deleted successfully');
          this.refresh$.next();
        },
        error: (err) => {
          console.error('Error deleting job:', err);
          alert('Failed to delete job');
        },
      });
    }
  }
}
