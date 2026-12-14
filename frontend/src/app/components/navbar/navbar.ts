import { Component, inject } from '@angular/core';
import { RouterLink, RouterLinkActive } from '@angular/router';

import { AuthService } from '../../core/auth.service';

@Component({
  selector: 'app-navbar',
  imports: [RouterLink, RouterLinkActive],
  template: `
    <nav class="navbar">
      <a routerLink="/" class="brand">📚 exam-prep</a>
      <div class="links">
        @if (auth.isLoggedIn()) {
          <a routerLink="/" routerLinkActive="active" [routerLinkActiveOptions]="{ exact: true }"
            >Decks</a
          >
          <a routerLink="/dashboard" routerLinkActive="active">Dashboard</a>
          <a routerLink="/decks/new" routerLinkActive="active">New deck</a>
          <span class="user">{{ auth.username() }}</span>
          <button type="button" class="link" (click)="auth.logout()">Log out</button>
        } @else {
          <a routerLink="/login" routerLinkActive="active">Log in</a>
          <a routerLink="/register" routerLinkActive="active">Register</a>
        }
      </div>
    </nav>
  `,
  styles: `
    .navbar {
      display: flex;
      align-items: center;
      justify-content: space-between;
      max-width: 760px;
      margin: 0 auto;
      padding: 0.9rem 1rem;
    }
    .brand {
      font-weight: 700;
      font-size: 1.15rem;
      color: var(--text);
      text-decoration: none;
    }
    .links {
      display: flex;
      align-items: center;
      gap: 1rem;
    }
    .links a {
      color: var(--muted);
      text-decoration: none;
      font-weight: 500;
    }
    .links a.active,
    .links a:hover {
      color: var(--primary);
    }
    .user {
      padding-left: 1rem;
      border-left: 1px solid var(--border);
      color: var(--text);
      font-weight: 600;
    }
    .links button.link {
      padding: 0;
      font-weight: 500;
    }
  `,
  host: { class: 'navbar-host' },
})
export class Navbar {
  protected readonly auth = inject(AuthService);
}
