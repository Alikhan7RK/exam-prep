import { Component } from '@angular/core';
import { RouterLink, RouterLinkActive } from '@angular/router';

@Component({
  selector: 'app-navbar',
  imports: [RouterLink, RouterLinkActive],
  template: `
    <nav class="navbar">
      <a routerLink="/" class="brand">📚 exam-prep</a>
      <div class="links">
        <a routerLink="/" routerLinkActive="active" [routerLinkActiveOptions]="{ exact: true }"
          >Decks</a
        >
        <a routerLink="/decks/new" routerLinkActive="active">New deck</a>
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
  `,
  host: { class: 'navbar-host' },
})
export class Navbar {}
