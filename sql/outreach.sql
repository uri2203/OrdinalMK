-- OrdinalMK — tablas de prospección (Supabase / Postgres)
-- Correr una vez en el SQL Editor del proyecto de Supabase.
-- Solo el servidor (llave service_role) las usa: RLS activo y sin políticas
-- públicas, así nadie las lee desde el navegador.

create table if not exists public.outreach_suppression (
  value       text primary key,            -- correo o dominio, en minúsculas
  is_domain   boolean not null default false,
  reason      text not null,               -- baja | rebote | queja | manual | ...
  source      text not null default '',    -- de dónde vino la baja
  created_at  timestamptz not null default now()
);

create table if not exists public.outreach_prospects (
  project     text not null,
  key         text not null,               -- correo o dominio (dedup)
  status      text not null default 'nuevo',
  email       text not null default '',
  country     text not null default '',
  created_at  timestamptz not null default now(),
  data        jsonb not null,              -- prospecto completo + prueba de origen
  primary key (project, key)
);

create table if not exists public.outreach_state (
  project     text primary key,
  paused      boolean not null default false,
  reason      text not null default '',
  updated_at  timestamptz not null default now()
);

alter table public.outreach_suppression enable row level security;
alter table public.outreach_prospects  enable row level security;
alter table public.outreach_state      enable row level security;

-- La lista de bajas no se borra: ni siquiera el servidor debería hacerlo.
revoke delete on public.outreach_suppression from anon, authenticated, service_role;
