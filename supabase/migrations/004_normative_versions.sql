-- NormaArq · Migración 004: familias normativas e historial de versiones.
-- Aditiva, reejecutable y sin alterar documentos ni relaciones existentes.
create table if not exists public.normative_families (
  id uuid primary key default gen_random_uuid(),
  jurisdiction text not null check (jurisdiction in ('CABA','Provincia de Buenos Aires','Otra')),
  municipality text,
  norm_type text not null,
  norm_number text,
  norm_year integer check (norm_year is null or norm_year between 1800 and 2200),
  title text,
  notes text,
  created_at timestamptz not null default now()
);
create index if not exists normative_families_lookup_idx
  on public.normative_families (jurisdiction, municipality, norm_type, norm_number, norm_year);

create table if not exists public.normative_versions (
  id bigint generated always as identity primary key,
  family_id uuid not null references public.normative_families(id) on delete cascade,
  source_document_id uuid not null references public.documents(id) on delete restrict,
  version_kind text not null check (version_kind in
    ('original','modificatoria','texto_ordenado','texto_consolidado','reglamentacion','anexo','otra')),
  version_label text,
  valid_from date,
  valid_to date,
  as_of_date date,
  verification_status text not null default 'Sin verificar'
    check (verification_status in ('Sin verificar','Verificada','Pendiente de verificación')),
  evidence_url text,
  change_summary text,
  notes text,
  created_at timestamptz not null default now(),
  check (valid_to is null or valid_from is null or valid_to >= valid_from),
  unique (family_id, source_document_id)
);
create index if not exists normative_versions_family_idx
  on public.normative_versions (family_id, valid_from, valid_to);
create index if not exists normative_versions_document_idx
  on public.normative_versions (source_document_id);

alter table public.normative_families enable row level security;
alter table public.normative_versions enable row level security;
revoke all on public.normative_families, public.normative_versions from anon, authenticated;
grant select, insert, update, delete on public.normative_families, public.normative_versions to service_role;
grant usage, select on sequence public.normative_versions_id_seq to service_role;
