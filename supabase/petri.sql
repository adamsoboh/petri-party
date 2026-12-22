-- Petri Party on the shared Anime Party accounts database. Run once (Supabase > SQL Editor); safe to re-run.
-- Adds Petri Party's game ids (petri_m / petri_d / petri_o / petri_a = MCAT / DAT / OAT / PA-CAT) to the score tables
-- and one synced Progress save per player. Nothing existing is removed: the old game ids stay allowed.
alter table public.daily_scores drop constraint if exists daily_scores_game_check;
alter table public.daily_scores add constraint daily_scores_game_check
  check (game = any (array['anime','naruto','onepiece','lol','pokemon','petri_m','petri_d','petri_o','petri_a']));
alter table public.endless_best drop constraint if exists endless_best_game_check;
alter table public.endless_best add constraint endless_best_game_check
  check (game = any (array['anime','naruto','onepiece','lol','pokemon','petri_m','petri_d','petri_o','petri_a']));

create table if not exists public.app_saves (
  user_id uuid not null references public.profiles (id) on delete cascade,
  app text not null check (app in ('petri')),
  data jsonb not null check (pg_column_size(data) < 400000),
  updated_at timestamptz not null default now(),
  primary key (user_id, app)
);
alter table public.app_saves enable row level security;
drop policy if exists "own saves read" on public.app_saves;
create policy "own saves read" on public.app_saves for select to authenticated using (user_id = (select auth.uid()));
drop policy if exists "own saves add" on public.app_saves;
create policy "own saves add" on public.app_saves for insert to authenticated with check (user_id = (select auth.uid()));
drop policy if exists "own saves change" on public.app_saves;
create policy "own saves change" on public.app_saves for update to authenticated using (user_id = (select auth.uid())) with check (user_id = (select auth.uid()));
grant select, insert, update on public.app_saves to authenticated;
