import { Component, OnInit, inject, signal } from '@angular/core';
import { FormControl, FormGroup, ReactiveFormsModule, Validators } from '@angular/forms';

import { ApiService } from '../../core/api.service';
import { AuthService } from '../../core/auth.service';
import { browserTimeZone } from '../../core/browser-time-zone';
import { REVIEW_SIZES, ReviewSize, reviewSize, saveReviewSize } from '../../core/review-size';
import { ErrorMessage } from '../../shared/error-message';
import { httpErrorMessage } from '../../shared/http-error';
import { ReviewAlgorithm } from '../../core/models';

interface PasswordErrors {
  current_password?: string[];
  new_password?: string[];
}
import { Loading } from '../../shared/loading';

export const MAX_DAILY_GOAL = 500;

/** Every IANA time zone the browser knows, plus `extra` ones (such as the saved zone). */
export function timeZoneOptions(...extra: string[]): string[] {
  let zones: string[] = [];
  try {
    zones = Intl.supportedValuesOf('timeZone');
  } catch {
    // Older browsers: offer the zones we know about.
  }
  return [...new Set([...zones, 'UTC', ...extra.filter(Boolean)])].sort();
}

@Component({
  selector: 'app-settings',
  imports: [ReactiveFormsModule, Loading, ErrorMessage],
  templateUrl: './settings.html',
  styleUrl: './settings.css',
})
export class Settings implements OnInit {
  private readonly api = inject(ApiService);
  private readonly auth = inject(AuthService);

  protected readonly maxGoal = MAX_DAILY_GOAL;
  protected readonly loading = signal(true);
  protected readonly loadError = signal('');

  protected readonly goalForm = new FormGroup({
    dailyGoal: new FormControl(20, {
      nonNullable: true,
      validators: [Validators.required, Validators.min(1), Validators.max(MAX_DAILY_GOAL)],
    }),
  });
  protected readonly savingGoal = signal(false);
  protected readonly goalError = signal('');
  protected readonly goalSaved = signal(false);

  protected readonly reviewSizes = REVIEW_SIZES;
  protected readonly reviewSize = signal<ReviewSize>(reviewSize());
  protected readonly reviewSizeSaved = signal(false);

  protected readonly algorithm = signal<ReviewAlgorithm>('leitner');
  protected readonly savingAlgorithm = signal(false);
  protected readonly algorithmSaved = signal(false);
  protected readonly algorithmError = signal('');

  protected readonly browserZone = browserTimeZone();
  protected readonly zones = signal(timeZoneOptions(this.browserZone));
  protected readonly timezoneForm = new FormGroup({
    timezone: new FormControl('', { nonNullable: true }),
  });
  protected readonly savingTimezone = signal(false);
  protected readonly timezoneError = signal('');
  protected readonly timezoneSaved = signal(false);

  protected readonly passwordForm = new FormGroup({
    current: new FormControl('', { nonNullable: true }),
    next: new FormControl('', { nonNullable: true }),
    confirm: new FormControl('', { nonNullable: true }),
  });
  protected readonly savingPassword = signal(false);
  protected readonly passwordErrors = signal<string[]>([]);
  protected readonly passwordChanged = signal(false);

  protected readonly deleteForm = new FormGroup({
    password: new FormControl('', { nonNullable: true }),
    understood: new FormControl(false, { nonNullable: true }),
  });
  protected readonly deletingAccount = signal(false);
  protected readonly deleteError = signal('');

  ngOnInit(): void {
    this.load();
  }

  protected load(): void {
    this.loading.set(true);
    this.loadError.set('');
    this.api.getSettings().subscribe({
      next: (settings) => {
        this.goalForm.setValue({ dailyGoal: settings.daily_goal });
        this.algorithm.set(settings.algorithm ?? 'leitner');
        this.showTimezone(settings.timezone);
        this.loading.set(false);
      },
      error: (err) => {
        this.loadError.set(httpErrorMessage(err, $localize`Could not load your settings.`));
        this.loading.set(false);
      },
    });
  }

  /** Saved on this device as soon as it is picked. */
  protected setReviewSize(size: ReviewSize): void {
    saveReviewSize(size);
    this.reviewSize.set(size);
    this.reviewSizeSaved.set(true);
  }

  /** Saved on the account as soon as it is picked; the next answer uses it. */
  protected setAlgorithm(algorithm: ReviewAlgorithm): void {
    const previous = this.algorithm();
    this.algorithm.set(algorithm);
    this.algorithmSaved.set(false);
    this.algorithmError.set('');
    this.savingAlgorithm.set(true);
    this.api.updateSettings({ algorithm }).subscribe({
      next: (settings) => {
        this.algorithm.set(settings.algorithm);
        this.savingAlgorithm.set(false);
        this.algorithmSaved.set(true);
      },
      error: (err) => {
        this.algorithm.set(previous);
        this.savingAlgorithm.set(false);
        this.algorithmError.set(
          httpErrorMessage(err, $localize`Could not save the review method.`),
        );
      },
    });
  }

  protected saveGoal(): void {
    this.goalSaved.set(false);
    const goal = this.goalForm.controls.dailyGoal;
    if (goal.invalid || !Number.isInteger(goal.value)) {
      this.goalError.set(
        $localize`Choose a whole number of cards from 1 to ${MAX_DAILY_GOAL}:max:.`,
      );
      return;
    }
    this.savingGoal.set(true);
    this.goalError.set('');
    this.api.updateSettings({ daily_goal: goal.value }).subscribe({
      next: (settings) => {
        this.goalForm.setValue({ dailyGoal: settings.daily_goal });
        this.savingGoal.set(false);
        this.goalSaved.set(true);
      },
      error: (err) => {
        this.savingGoal.set(false);
        this.goalError.set(
          err.error?.daily_goal?.[0] ?? httpErrorMessage(err, $localize`Could not save your goal.`),
        );
      },
    });
  }

  protected useBrowserZone(): void {
    this.timezoneForm.setValue({ timezone: this.browserZone });
    this.timezoneSaved.set(false);
  }

  protected saveTimezone(): void {
    this.timezoneSaved.set(false);
    this.savingTimezone.set(true);
    this.timezoneError.set('');
    const { timezone } = this.timezoneForm.getRawValue();
    this.api.updateSettings({ timezone }).subscribe({
      next: (settings) => {
        this.showTimezone(settings.timezone);
        this.savingTimezone.set(false);
        this.timezoneSaved.set(true);
      },
      error: (err) => {
        this.savingTimezone.set(false);
        this.timezoneError.set(
          err.error?.timezone?.[0] ??
            httpErrorMessage(err, $localize`Could not save your time zone.`),
        );
      },
    });
  }

  private showTimezone(timezone: string): void {
    this.zones.set(timeZoneOptions(this.browserZone, timezone));
    this.timezoneForm.setValue({ timezone });
  }

  /** Delete the account for good, then log out. */
  protected deleteAccount(): void {
    const { password, understood } = this.deleteForm.getRawValue();
    if (!understood) {
      this.deleteError.set(
        $localize`Tick the box to confirm that your data will be deleted for good.`,
      );
      return;
    }
    if (!password) {
      this.deleteError.set($localize`Enter your password to delete your account.`);
      return;
    }
    this.deletingAccount.set(true);
    this.deleteError.set('');
    this.api.deleteAccount(password).subscribe({
      next: () => this.auth.logout(), // the account is gone: back to the login page
      error: (err) => {
        this.deletingAccount.set(false);
        const messages = (err.error?.password ?? []) as string[];
        this.deleteError.set(
          messages[0] ??
            httpErrorMessage(err, $localize`Could not delete your account. Please try again.`),
        );
      },
    });
  }

  protected changePassword(): void {
    this.passwordChanged.set(false);
    const { current, next, confirm } = this.passwordForm.getRawValue();
    if (!current || !next) {
      this.passwordErrors.set([$localize`Enter your current password and a new one.`]);
      return;
    }
    if (next !== confirm) {
      this.passwordErrors.set([$localize`The new passwords do not match.`]);
      return;
    }
    this.savingPassword.set(true);
    this.passwordErrors.set([]);
    this.api.changePassword(current, next).subscribe({
      next: () => {
        this.savingPassword.set(false);
        this.passwordChanged.set(true);
        this.passwordForm.reset();
      },
      error: (err) => {
        this.savingPassword.set(false);
        const body = (err.error ?? {}) as PasswordErrors;
        const messages = [...(body.current_password ?? []), ...(body.new_password ?? [])];
        this.passwordErrors.set(
          messages.length
            ? messages
            : [httpErrorMessage(err, $localize`Could not change your password. Please try again.`)],
        );
      },
    });
  }
}
