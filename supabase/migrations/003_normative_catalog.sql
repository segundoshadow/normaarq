-- NormaArq · Migración 003: catálogo normativo y trazabilidad de vigencia.
-- No elimina datos ni altera los documentos ya incorporados. Reejecutable.
alter table public.documents
  add column if not exists norm_year integer,
  add column if not exists issuing_authority text,
  add column if not exists publication_reference text,
  add column if not exists effective_from date,
  add column if not exists effective_to date,
  add column if not exists status_verified_at date,
  add column if not exists status_evidence_url text,
  add column if not exists source_checked_at date;
alter table public.documents drop constraint if exists documents_norm_year_check;
alter table public.documents add constraint documents_norm_year_check
  check (norm_year is null or norm_year between 1800 and 2200);
alter table public.documents drop constraint if exists documents_effective_dates_check;
alter table public.documents add constraint documents_effective_dates_check
  check (effective_to is null or effective_from is null or effective_to >= effective_from);
create index if not exists documents_norm_identity_idx
  on public.documents (jurisdiction, municipality, norm_type, norm_number, norm_year);
create index if not exists documents_effective_dates_idx
  on public.documents (effective_from, effective_to);
create table if not exists public.document_relations (
  id bigint generated always as identity primary key,
  document_id uuid not null references public.documents(id) on delete cascade,
  related_document_id uuid not null references public.documents(id) on delete cascade,
  relation_type text not null check (relation_type in
    ('modifica','modificada_por','deroga','derogada_por','reglamenta','reglamentada_por','texto_ordenado_de','complementa','relacionada')),
  relation_date date, evidence_url text, notes text,
  created_at timestamptz not null default now(),
  check (document_id <> related_document_id),
  unique (document_id, related_document_id, relation_type)
);
create index if not exists document_relations_document_idx on public.document_relations(document_id);
create index if not exists document_relations_related_idx on public.document_relations(related_document_id);
alter table public.document_relations enable row level security;
revoke all on public.document_relations from anon, authenticated;
grant select, insert, update, delete on public.document_relations to service_role;
grant usage, select on sequence public.document_relations_id_seq to service_role;
