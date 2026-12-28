-- OrdinalMK — tabla de crecimiento (engine/growth/store.py)
-- Correr una vez en el SQL Editor de Supabase (mismo proyecto que outreach.sql).
-- Solo el servidor (service_role) la usa: RLS activo y sin políticas públicas.
--
-- kind: consent | lifecycle | referral_code | referral_event | event
-- Los consentimientos (kind = 'consent') son prueba legal: no se borran.

create table if not exists public.growth_records (
  kind        text not null,
  project     text not null,
  key         text not null,
  data        jsonb not null,
  updated_at  timestamptz not null default now(),
  primary key (kind, project, key)
);

create index if not exists growth_records_kind_project on public.growth_records (kind, project);

alter table public.growth_records enable row level security;

-- Nadie borra registros (consentimientos y bitácora de envíos son evidencia).
revoke delete on public.growth_records from anon, authenticated, service_role;
