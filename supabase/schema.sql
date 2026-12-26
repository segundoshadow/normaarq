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
  sanction_date date,
  publication_date date,
  consolidated_at date,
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

-- No se habilita acceso público a los documentos ni a sus páginas.
alter table public.documents enable row level security;
alter table public.document_pages enable row level security;
revoke all on public.documents from anon, authenticated;
revoke all on public.document_pages from anon, authenticated;

-- Bucket privado para conservar los PDF originales.
insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('normaarq-pdfs', 'normaarq-pdfs', false, 52428800, array['application/pdf'])
on conflict (id) do nothing;

-- No crear políticas para anon/authenticated. El backend usa credencial secreta
-- guardada exclusivamente en Streamlit Secrets; nunca en GitHub.
