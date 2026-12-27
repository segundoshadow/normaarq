-- NormaArq · Migración 008: espacio de trabajo de un único arquitecto.
-- Sin usuarios ni autenticación en esta etapa: una sola instalación privada.
create table if not exists public.workspace_state (
  id smallint primary key check (id = 1),
  payload jsonb not null default '{"projects":[],"active_project":null}'::jsonb,
  updated_at timestamptz not null default now()
);
alter table public.workspace_state enable row level security;
revoke all on public.workspace_state from public, anon, authenticated;
grant select, insert, update, delete on public.workspace_state to service_role;
