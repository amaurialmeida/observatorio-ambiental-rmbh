-- ORMBH-IA · caderno editorial
create extension if not exists pgcrypto;
create table if not exists public.ormbh_events (
  id uuid primary key default gen_random_uuid(),
  created_at timestamptz not null default now(),
  created_by uuid references auth.users(id) on delete set null,
  title text not null,
  event_type text not null,
  city text not null,
  state text not null default 'MG',
  event_date date not null default current_date,
  summary text not null,
  source_url text,
  published boolean not null default false
);
alter table public.ormbh_events enable row level security;
create policy "public read published ORMBH events" on public.ormbh_events for select using (published = true);
create index if not exists ormbh_events_date_idx on public.ormbh_events(event_date desc);
-- Para produção, acrescente políticas de insert/update/delete para o e-mail administrador.
-- Nunca coloque a service_role no Streamlit Cloud.
