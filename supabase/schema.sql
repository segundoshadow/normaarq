-- NormaArq: esquema inicial de persistencia.
-- Ejecutar en Supabase > SQL Editor. Tablas privadas: acceso solo desde backend.
create extension if not exists pgcrypto;

create table if not exists public.documents (
  id uuid primary key default gen_random_uuid(),
  filename text not null,
  sha256 text not null,
  jurisdiction text not null check (jurisdiction in ('CABA','Provincia de Buenos Aires','Otra')),
  municipality text,
  norm_type text not null,
  norm_number text,
  norm_year integer check (norm_year is null or norm_year between 1800 and 2200),
  issuing_authority text,
  publication_reference text,
  sanction_date date,
  publication_date date,
  consolidated_at date,
  effective_from date,
  effective_to date,
  status_verified_at date,
  status_evidence_url text,
  source_checked_at date,
  status text not null default 'Sin verificar'
    check (status in ('Sin verificar','Vigente','Modificada','Derogada','Texto ordenado')),
  official_source_url text,
  official_source_name text,
  notes text,
  storage_path text,
  created_at timestamptz not null default now(),
  unique (sha256)
);

create table if not exists public.document_pages (
  id bigint generated always as identity primary key,
  document_id uuid not null references public.documents(id) on delete cascade,
  page_number integer not null check (page_number > 0),
  content text not null,
  created_at timestamptz not null default now(),
  unique(document_id, page_number)
);

create index if not exists document_pages_document_id_idx on public.document_pages(document_id);
create index if not exists documents_jurisdiction_idx on public.documents(jurisdiction);
create index if not exists documents_status_idx on public.documents(status);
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

-- No se habilita acceso público a los documentos ni a sus páginas.
alter table public.documents enable row level security;
alter table public.document_pages enable row level security;
revoke all on public.documents from anon, authenticated;
revoke all on public.document_pages from anon, authenticated;

-- Acceso del backend. La clave service_role / sb_secret_ se guarda solo
-- en Streamlit Secrets y nunca se expone al navegador.
grant usage on schema public to service_role;
grant select, insert, update, delete on public.documents to service_role;
grant select, insert, update, delete on public.document_pages to service_role;
grant usage, select on sequence public.document_pages_id_seq to service_role;

-- Bucket privado para conservar los PDF originales.
insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('normaarq-pdfs', 'normaarq-pdfs', false, 52428800, array['application/pdf'])
on conflict (id) do nothing;

-- Permisos de backend para operar sobre el bucket privado.
grant usage on schema storage to service_role;
grant select on storage.buckets to service_role;
grant select, insert, update, delete on storage.objects to service_role;

-- No crear políticas para anon/authenticated. El backend usa credencial secreta
-- guardada exclusivamente en Streamlit Secrets; nunca en GitHub.

alter table public.document_pages
  add column if not exists search_vector tsvector
  generated always as (to_tsvector('spanish'::regconfig, coalesce(content, ''))) stored;

create index if not exists document_pages_search_vector_idx
  on public.document_pages using gin (search_vector);

create or replace function public.search_document_pages(
  search_query text,
  filter_jurisdiction text default 'Todas',
  max_results integer default 10
)
returns table (
  document_id uuid,
  filename text,
  jurisdiction text,
  municipality text,
  norm_type text,
  norm_number text,
  status text,
  official_source_name text,
  official_source_url text,
  page_number integer,
  content text,
  rank real
)
language sql
stable
security invoker
set search_path = public
as $$
  select
    d.id,
    d.filename,
    d.jurisdiction,
    d.municipality,
    d.norm_type,
    d.norm_number,
    d.status,
    d.official_source_name,
    d.official_source_url,
    p.page_number,
    p.content,
    ts_rank_cd(p.search_vector, websearch_to_tsquery('spanish', search_query))::real
  from public.document_pages p
  join public.documents d on d.id = p.document_id
  where length(btrim(coalesce(search_query, ''))) > 0
    and p.search_vector @@ websearch_to_tsquery('spanish', search_query)
    and (filter_jurisdiction = 'Todas' or d.jurisdiction = filter_jurisdiction)
  order by
    ts_rank_cd(p.search_vector, websearch_to_tsquery('spanish', search_query)) desc,
    d.filename asc,
    p.page_number asc
  limit greatest(1, least(coalesce(max_results, 10), 50));
$$;

revoke all on function public.search_document_pages(text, text, integer) from public, anon, authenticated;
grant execute on function public.search_document_pages(text, text, integer) to service_role;


-- Familias normativas e historial de versiones (equivalente a migración 004).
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


-- Artículos citables y revisión de extracción (equivalente a migración 005).
-- NormaArq · Migración 005: artículos y unidades normativas.
-- Los artículos se incorporan como unidades citables, pero nunca se consideran
-- verificados por el solo hecho de haber sido extraídos automáticamente.
create table if not exists public.document_articles (
  id bigint generated always as identity primary key,
  document_id uuid not null references public.documents(id) on delete cascade,
  article_number text not null,
  article_title text,
  content text not null,
  page_start integer not null check (page_start > 0),
  page_end integer not null check (page_end >= page_start),
  extraction_method text not null default 'manual'
    check (extraction_method in ('manual','pdf_text_heuristic','ocr','import')),
  extraction_status text not null default 'pendiente'
    check (extraction_status in ('pendiente','revisado','rechazado')),
  verification_status text not null default 'sin_verificar'
    check (verification_status in ('sin_verificar','verificado','requiere_revision')),
  evidence_note text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (document_id, article_number)
);
create index if not exists document_articles_document_idx
  on public.document_articles(document_id, page_start);
create index if not exists document_articles_number_idx
  on public.document_articles(article_number);
create index if not exists document_articles_content_search_idx
  on public.document_articles using gin (to_tsvector('spanish'::regconfig, coalesce(content,'')));
alter table public.document_articles enable row level security;
revoke all on public.document_articles from anon, authenticated;
grant select, insert, update, delete on public.document_articles to service_role;
grant usage, select on sequence public.document_articles_id_seq to service_role;



-- Índice y consulta de artículos con referencias a documento y paginación fuente.
alter table public.document_articles
  add column if not exists search_vector tsvector
  generated always as (
    to_tsvector('spanish'::regconfig,
      coalesce(article_number,'') || ' ' ||
      coalesce(article_title,'') || ' ' ||
      coalesce(content,''))
  ) stored;
create index if not exists document_articles_search_vector_idx
  on public.document_articles using gin (search_vector);

create or replace function public.search_document_articles(
  search_query text,
  filter_jurisdiction text default 'Todas',
  max_results integer default 20
)
returns table (
  article_id bigint, document_id uuid, filename text, jurisdiction text,
  municipality text, norm_type text, norm_number text, article_number text,
  article_title text, page_start integer, page_end integer, content text,
  extraction_status text, verification_status text, rank real
)
language sql stable security invoker set search_path = public
as $$
  select a.id, d.id, d.filename, d.jurisdiction, d.municipality,
    d.norm_type, d.norm_number, a.article_number, a.article_title,
    a.page_start, a.page_end, a.content, a.extraction_status,
    a.verification_status,
    ts_rank_cd(a.search_vector, websearch_to_tsquery('spanish', search_query))::real
  from public.document_articles a
  join public.documents d on d.id = a.document_id
  where length(btrim(coalesce(search_query, ''))) > 0
    and a.search_vector @@ websearch_to_tsquery('spanish', search_query)
    and (filter_jurisdiction = 'Todas' or d.jurisdiction = filter_jurisdiction)
  order by ts_rank_cd(a.search_vector, websearch_to_tsquery('spanish', search_query)) desc,
    d.filename asc, a.article_number asc
  limit greatest(1, least(coalesce(max_results, 20), 50));
$$;
revoke all on function public.search_document_articles(text, text, integer) from public, anon, authenticated;
grant execute on function public.search_document_articles(text, text, integer) to service_role;


-- Fuentes HTML y ubicadores sin paginación artificial (migración 006).
alter table public.documents
  add column if not exists source_format text not null default 'pdf'
  check (source_format in ('pdf','html'));
alter table public.document_articles
  alter column page_start drop not null,
  alter column page_end drop not null,
  add column if not exists source_locator text,
  add column if not exists source_url text;
alter table public.document_articles
  drop constraint if exists document_articles_extraction_method_check;
alter table public.document_articles
  add constraint document_articles_extraction_method_check
  check (extraction_method in ('manual','pdf_text_heuristic','ocr','import','html_import'));
drop function if exists public.search_document_articles(text, text, integer);
create function public.search_document_articles(
  search_query text,
  filter_jurisdiction text default 'Todas',
  max_results integer default 20
)
returns table (
  article_id bigint, document_id uuid, filename text, jurisdiction text,
  municipality text, norm_type text, norm_number text, article_number text,
  article_title text, page_start integer, page_end integer,
  source_locator text, source_url text, content text,
  extraction_status text, verification_status text, rank real
)
language sql stable security invoker set search_path = public
as $$
  select a.id, d.id, d.filename, d.jurisdiction, d.municipality,
    d.norm_type, d.norm_number, a.article_number, a.article_title,
    a.page_start, a.page_end, a.source_locator,
    coalesce(a.source_url, d.official_source_url), a.content,
    a.extraction_status, a.verification_status,
    ts_rank_cd(a.search_vector, websearch_to_tsquery('spanish', search_query))::real
  from public.document_articles a
  join public.documents d on d.id = a.document_id
  where length(btrim(coalesce(search_query, ''))) > 0
    and a.search_vector @@ websearch_to_tsquery('spanish', search_query)
    and (filter_jurisdiction = 'Todas' or d.jurisdiction = filter_jurisdiction)
  order by ts_rank_cd(a.search_vector, websearch_to_tsquery('spanish', search_query)) desc,
    d.filename asc, a.article_number asc
  limit greatest(1, least(coalesce(max_results, 20), 50));
$$;
-- Búsqueda de artículos con coincidencia directa por número y sufijo (migración 007).
-- NormaArq · Migración 007: coincidencia exacta por número de artículo.
-- Permite localizar artículos como "52 bis" aunque PostgreSQL no los recupere
-- correctamente mediante el analizador de texto completo en español.

drop function if exists public.search_document_articles(text, text, integer);

create function public.search_document_articles(
  search_query text,
  filter_jurisdiction text default 'Todas',
  max_results integer default 20
)
returns table (
  article_id bigint, document_id uuid, filename text, jurisdiction text,
  municipality text, norm_type text, norm_number text, article_number text,
  article_title text, page_start integer, page_end integer,
  source_locator text, source_url text, content text,
  extraction_status text, verification_status text, rank real
)
language sql stable security invoker set search_path = public
as $$
  with query_parts as (
    select
      regexp_replace(
        lower(regexp_replace(btrim(coalesce(search_query, '')),
          '^(art(iculo|ículo)?\.?[[:space:]]*)', '', 'i')),
        '[[:space:]]+', ' ', 'g'
      ) as article_key,
      websearch_to_tsquery('spanish', coalesce(search_query, '')) as ts_query
  )
  select
    a.id, d.id, d.filename, d.jurisdiction, d.municipality,
    d.norm_type, d.norm_number, a.article_number, a.article_title,
    a.page_start, a.page_end, a.source_locator,
    coalesce(a.source_url, d.official_source_url), a.content,
    a.extraction_status, a.verification_status,
    case
      when regexp_replace(lower(btrim(a.article_number)),
        '[[:space:]]+', ' ', 'g') = q.article_key then 1.0
      else ts_rank_cd(a.search_vector, q.ts_query)
    end::real
  from public.document_articles a
  join public.documents d on d.id = a.document_id
  cross join query_parts q
  where length(btrim(coalesce(search_query, ''))) > 0
    and (
      regexp_replace(lower(btrim(a.article_number)),
        '[[:space:]]+', ' ', 'g') = q.article_key
      or a.search_vector @@ q.ts_query
    )
    and (filter_jurisdiction = 'Todas' or d.jurisdiction = filter_jurisdiction)
  order by
    case when regexp_replace(lower(btrim(a.article_number)),
      '[[:space:]]+', ' ', 'g') = q.article_key then 0 else 1 end,
    ts_rank_cd(a.search_vector, q.ts_query) desc,
    d.filename asc, a.article_number asc
  limit greatest(1, least(coalesce(max_results, 20), 50));
$$;

revoke all on function public.search_document_articles(text, text, integer) from public, anon, authenticated;
grant execute on function public.search_document_articles(text, text, integer) to service_role;


-- Espacio de trabajo persistente para una instalación de un único arquitecto.
create table if not exists public.workspace_state (
  id smallint primary key check (id = 1),
  payload jsonb not null default '{"projects":[],"active_project":null}'::jsonb,
  updated_at timestamptz not null default now()
);
alter table public.workspace_state enable row level security;
revoke all on public.workspace_state from public, anon, authenticated;
grant select, insert, update, delete on public.workspace_state to service_role;
