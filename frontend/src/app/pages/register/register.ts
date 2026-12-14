import { HttpErrorResponse } from '@angular/common/http';
import { Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';

import { AuthService } from '../../core/auth.service';

type FieldErrors = Partial<Record<'username' | 'email' | 'password', string[]>>;

@Component({
  selector: 'app-register',
  imports: [FormsModule, RouterLink],
  templateUrl: './register.html',
  styleUrl: '../../shared/auth-form.css',
})
export class Register {
  private readonly auth = inject(AuthService);
  private readonly router = inject(Router);

  protected username = '';
  protected email = '';
  protected password = '';
  protected confirm = '';
  protected readonly loading = signal(false);
  protected readonly error = signal('');
  protected readonly fieldErrors = signal<FieldErrors>({});

  protected submit(): void {
    this.error.set('');
    this.fieldErrors.set({});
    if (!this.username || !this.password) {
      this.error.set('Username and password are required.');
      return;
    }
    if (this.password !== this.confirm) {
      this.fieldErrors.set({ password: ['Passwords do not match.'] });
      return;
    }
    this.loading.set(true);
    this.auth
      .register({ username: this.username, email: this.email || undefined, password: this.password })
      .subscribe({
        next: () => this.router.navigateByUrl('/'),
        error: (err: HttpErrorResponse) => {
          this.loading.set(false);
          if (err.status === 400 && err.error && typeof err.error === 'object') {
            this.fieldErrors.set(err.error);
          } else {
            this.error.set('Could not create the account. Is the backend running?');
          }
        },
      });
  }
}
