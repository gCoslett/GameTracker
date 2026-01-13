--
-- PostgreSQL database dump
--

\restrict ETiPiCsg7meJAx1wmsP0UQWzaQEIVQwZELLiVs6782IazOoFmwAQzxhrDME88Cu

-- Dumped from database version 16.10 (Ubuntu 16.10-0ubuntu0.24.04.1)
-- Dumped by pg_dump version 16.10 (Ubuntu 16.10-0ubuntu0.24.04.1)

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

--
-- Name: app; Type: SCHEMA; Schema: -; Owner: app_owner
--

CREATE SCHEMA app;


ALTER SCHEMA app OWNER TO app_owner;

--
-- Name: intarray; Type: EXTENSION; Schema: -; Owner: -
--

CREATE EXTENSION IF NOT EXISTS intarray WITH SCHEMA app;


--
-- Name: EXTENSION intarray; Type: COMMENT; Schema: -; Owner: 
--

COMMENT ON EXTENSION intarray IS 'functions, operators, and index support for 1-D arrays of integers';


SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: boys; Type: TABLE; Schema: app; Owner: app_owner
--

CREATE TABLE app.boys (
    boy text NOT NULL,
    boy_id integer NOT NULL,
    gamer_tags text[]
);


ALTER TABLE app.boys OWNER TO app_owner;

--
-- Name: parent_game; Type: TABLE; Schema: app; Owner: app_owner
--

CREATE TABLE app.parent_game (
    parent_game_name text NOT NULL,
    parent_game_id integer NOT NULL
);


ALTER TABLE app.parent_game OWNER TO app_owner;

--
-- Name: game_game_id_seq; Type: SEQUENCE; Schema: app; Owner: app_owner
--

CREATE SEQUENCE app.game_game_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE app.game_game_id_seq OWNER TO app_owner;

--
-- Name: game_game_id_seq; Type: SEQUENCE OWNED BY; Schema: app; Owner: app_owner
--

ALTER SEQUENCE app.game_game_id_seq OWNED BY app.parent_game.parent_game_id;


--
-- Name: game_type; Type: TABLE; Schema: app; Owner: app_owner
--

CREATE TABLE app.game_type (
    parent_game_id integer NOT NULL,
    game_type_name text NOT NULL,
    game_type_id integer NOT NULL
);


ALTER TABLE app.game_type OWNER TO app_owner;

--
-- Name: game_type_game_type_id_seq; Type: SEQUENCE; Schema: app; Owner: app_owner
--

CREATE SEQUENCE app.game_type_game_type_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE app.game_type_game_type_id_seq OWNER TO app_owner;

--
-- Name: game_type_game_type_id_seq; Type: SEQUENCE OWNED BY; Schema: app; Owner: app_owner
--

ALTER SEQUENCE app.game_type_game_type_id_seq OWNED BY app.game_type.game_type_id;


--
-- Name: result; Type: TABLE; Schema: app; Owner: app_owner
--

CREATE TABLE app.result (
    session_id integer NOT NULL,
    player_id integer NOT NULL,
    score numeric,
    placement integer,
    team text,
    metrics jsonb,
    result_id integer NOT NULL
);


ALTER TABLE app.result OWNER TO app_owner;

--
-- Name: session; Type: TABLE; Schema: app; Owner: app_owner
--

CREATE TABLE app.session (
    game_id integer NOT NULL,
    played_on date DEFAULT now() NOT NULL,
    notes text,
    source text DEFAULT 'manual'::text NOT NULL,
    external_ref text,
    game_type_id integer,
    shan_game boolean,
    result text,
    session_id integer NOT NULL,
    CONSTRAINT session_result_chk CHECK (((result = ANY (ARRAY['win'::text, 'loss'::text, 'remake'::text])) OR (result IS NULL)))
);


ALTER TABLE app.session OWNER TO app_owner;

--
-- Name: v_team_roster; Type: VIEW; Schema: app; Owner: app_owner
--

CREATE VIEW app.v_team_roster AS
 SELECT s.session_id,
    COALESCE(NULLIF(r.team, ''::text), 'unknown'::text) AS team,
    s.played_on,
    s.result,
    array_agg(r.player_id ORDER BY r.player_id) AS roster
   FROM (app.session s
     JOIN app.result r ON ((r.session_id = s.session_id)))
  WHERE (r.player_id IS NOT NULL)
  GROUP BY s.session_id, COALESCE(NULLIF(r.team, ''::text), 'unknown'::text), s.played_on, s.result;


ALTER VIEW app.v_team_roster OWNER TO app_owner;

--
-- Name: mv_team_roster; Type: MATERIALIZED VIEW; Schema: app; Owner: app_owner
--

CREATE MATERIALIZED VIEW app.mv_team_roster AS
 SELECT session_id,
    team,
    played_on,
    result,
    roster
   FROM app.v_team_roster
  WITH NO DATA;


ALTER MATERIALIZED VIEW app.mv_team_roster OWNER TO app_owner;

--
-- Name: player_player_id_seq; Type: SEQUENCE; Schema: app; Owner: app_owner
--

CREATE SEQUENCE app.player_player_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE app.player_player_id_seq OWNER TO app_owner;

--
-- Name: player_player_id_seq; Type: SEQUENCE OWNED BY; Schema: app; Owner: app_owner
--

ALTER SEQUENCE app.player_player_id_seq OWNED BY app.boys.boy_id;


--
-- Name: result_result_id_seq; Type: SEQUENCE; Schema: app; Owner: app_owner
--

CREATE SEQUENCE app.result_result_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE app.result_result_id_seq OWNER TO app_owner;

--
-- Name: result_result_id_seq; Type: SEQUENCE OWNED BY; Schema: app; Owner: app_owner
--

ALTER SEQUENCE app.result_result_id_seq OWNED BY app.result.result_id;


--
-- Name: session_session_id_seq; Type: SEQUENCE; Schema: app; Owner: app_owner
--

CREATE SEQUENCE app.session_session_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE app.session_session_id_seq OWNER TO app_owner;

--
-- Name: session_session_id_seq; Type: SEQUENCE OWNED BY; Schema: app; Owner: app_owner
--

ALTER SEQUENCE app.session_session_id_seq OWNED BY app.session.session_id;


--
-- Name: stg_master; Type: TABLE; Schema: app; Owner: app_owner
--

CREATE TABLE app.stg_master (
    session_game_id text,
    game_mode text,
    game_type_id integer,
    result text,
    played_on text,
    moon text,
    garrett text,
    vincent text,
    john text,
    luther text,
    shan text,
    cartoon text,
    teeb text,
    ming text,
    featuring text,
    shan_games text,
    session_id text,
    base_game_id integer
);


ALTER TABLE app.stg_master OWNER TO app_owner;

--
-- Name: boys boy_id; Type: DEFAULT; Schema: app; Owner: app_owner
--

ALTER TABLE ONLY app.boys ALTER COLUMN boy_id SET DEFAULT nextval('app.player_player_id_seq'::regclass);


--
-- Name: game_type game_type_id; Type: DEFAULT; Schema: app; Owner: app_owner
--

ALTER TABLE ONLY app.game_type ALTER COLUMN game_type_id SET DEFAULT nextval('app.game_type_game_type_id_seq'::regclass);


--
-- Name: parent_game parent_game_id; Type: DEFAULT; Schema: app; Owner: app_owner
--

ALTER TABLE ONLY app.parent_game ALTER COLUMN parent_game_id SET DEFAULT nextval('app.game_game_id_seq'::regclass);


--
-- Name: result result_id; Type: DEFAULT; Schema: app; Owner: app_owner
--

ALTER TABLE ONLY app.result ALTER COLUMN result_id SET DEFAULT nextval('app.result_result_id_seq'::regclass);


--
-- Name: session session_id; Type: DEFAULT; Schema: app; Owner: app_owner
--

ALTER TABLE ONLY app.session ALTER COLUMN session_id SET DEFAULT nextval('app.session_session_id_seq'::regclass);


--
-- Name: boys contributor_nickname_key; Type: CONSTRAINT; Schema: app; Owner: app_owner
--

ALTER TABLE ONLY app.boys
    ADD CONSTRAINT contributor_nickname_key UNIQUE (boy);


--
-- Name: game_type game_type_game_id_name_key; Type: CONSTRAINT; Schema: app; Owner: app_owner
--

ALTER TABLE ONLY app.game_type
    ADD CONSTRAINT game_type_game_id_name_key UNIQUE (parent_game_id, game_type_name);


--
-- Name: game_type game_type_pkey; Type: CONSTRAINT; Schema: app; Owner: app_owner
--

ALTER TABLE ONLY app.game_type
    ADD CONSTRAINT game_type_pkey PRIMARY KEY (game_type_id);


--
-- Name: parent_game parent_game_name_key; Type: CONSTRAINT; Schema: app; Owner: app_owner
--

ALTER TABLE ONLY app.parent_game
    ADD CONSTRAINT parent_game_name_key UNIQUE (parent_game_name);


--
-- Name: parent_game parent_game_pkey; Type: CONSTRAINT; Schema: app; Owner: app_owner
--

ALTER TABLE ONLY app.parent_game
    ADD CONSTRAINT parent_game_pkey PRIMARY KEY (parent_game_id);


--
-- Name: boys player_pkey; Type: CONSTRAINT; Schema: app; Owner: app_owner
--

ALTER TABLE ONLY app.boys
    ADD CONSTRAINT player_pkey PRIMARY KEY (boy_id);


--
-- Name: result result_pkey; Type: CONSTRAINT; Schema: app; Owner: app_owner
--

ALTER TABLE ONLY app.result
    ADD CONSTRAINT result_pkey PRIMARY KEY (result_id);


--
-- Name: result result_session_id_player_id_key; Type: CONSTRAINT; Schema: app; Owner: app_owner
--

ALTER TABLE ONLY app.result
    ADD CONSTRAINT result_session_id_player_id_key UNIQUE (session_id, player_id);


--
-- Name: session session_pkey; Type: CONSTRAINT; Schema: app; Owner: app_owner
--

ALTER TABLE ONLY app.session
    ADD CONSTRAINT session_pkey PRIMARY KEY (session_id);


--
-- Name: session session_source_external_ref_uniq; Type: CONSTRAINT; Schema: app; Owner: app_owner
--

ALTER TABLE ONLY app.session
    ADD CONSTRAINT session_source_external_ref_uniq UNIQUE (source, external_ref);


--
-- Name: mv_team_roster_played_on_idx; Type: INDEX; Schema: app; Owner: app_owner
--

CREATE INDEX mv_team_roster_played_on_idx ON app.mv_team_roster USING btree (played_on DESC);


--
-- Name: mv_team_roster_roster_gin_idx; Type: INDEX; Schema: app; Owner: app_owner
--

CREATE INDEX mv_team_roster_roster_gin_idx ON app.mv_team_roster USING gin (roster app.gin__int_ops);


--
-- Name: mv_team_roster_uq; Type: INDEX; Schema: app; Owner: app_owner
--

CREATE UNIQUE INDEX mv_team_roster_uq ON app.mv_team_roster USING btree (session_id, team, played_on, result);


--
-- Name: result_player_idx; Type: INDEX; Schema: app; Owner: app_owner
--

CREATE INDEX result_player_idx ON app.result USING btree (player_id);


--
-- Name: session_game_time_idx; Type: INDEX; Schema: app; Owner: app_owner
--

CREATE INDEX session_game_time_idx ON app.session USING btree (game_id, played_on DESC);


--
-- Name: session_game_type_time_idx; Type: INDEX; Schema: app; Owner: app_owner
--

CREATE INDEX session_game_type_time_idx ON app.session USING btree (game_type_id, played_on DESC);


--
-- Name: session_source_ref_idx; Type: INDEX; Schema: app; Owner: app_owner
--

CREATE INDEX session_source_ref_idx ON app.session USING btree (source, external_ref);


--
-- Name: game_type game_type_game_id_fkey; Type: FK CONSTRAINT; Schema: app; Owner: app_owner
--

ALTER TABLE ONLY app.game_type
    ADD CONSTRAINT game_type_game_id_fkey FOREIGN KEY (parent_game_id) REFERENCES app.parent_game(parent_game_id);


--
-- Name: result result_player_id_fkey; Type: FK CONSTRAINT; Schema: app; Owner: app_owner
--

ALTER TABLE ONLY app.result
    ADD CONSTRAINT result_player_id_fkey FOREIGN KEY (player_id) REFERENCES app.boys(boy_id) ON DELETE RESTRICT;


--
-- Name: result result_session_id_fkey; Type: FK CONSTRAINT; Schema: app; Owner: app_owner
--

ALTER TABLE ONLY app.result
    ADD CONSTRAINT result_session_id_fkey FOREIGN KEY (session_id) REFERENCES app.session(session_id) ON UPDATE CASCADE ON DELETE RESTRICT DEFERRABLE;


--
-- Name: session session_game_id_fkey; Type: FK CONSTRAINT; Schema: app; Owner: app_owner
--

ALTER TABLE ONLY app.session
    ADD CONSTRAINT session_game_id_fkey FOREIGN KEY (game_id) REFERENCES app.parent_game(parent_game_id);


--
-- Name: session session_game_type_id_fkey; Type: FK CONSTRAINT; Schema: app; Owner: app_owner
--

ALTER TABLE ONLY app.session
    ADD CONSTRAINT session_game_type_id_fkey FOREIGN KEY (game_type_id) REFERENCES app.game_type(game_type_id);


--
-- Name: SCHEMA app; Type: ACL; Schema: -; Owner: app_owner
--

GRANT USAGE ON SCHEMA app TO app_runtime;


--
-- Name: TABLE boys; Type: ACL; Schema: app; Owner: app_owner
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE app.boys TO app_runtime;


--
-- Name: TABLE parent_game; Type: ACL; Schema: app; Owner: app_owner
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE app.parent_game TO app_runtime;


--
-- Name: SEQUENCE game_game_id_seq; Type: ACL; Schema: app; Owner: app_owner
--

GRANT SELECT,USAGE ON SEQUENCE app.game_game_id_seq TO app_runtime;


--
-- Name: TABLE game_type; Type: ACL; Schema: app; Owner: app_owner
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE app.game_type TO app_runtime;


--
-- Name: SEQUENCE game_type_game_type_id_seq; Type: ACL; Schema: app; Owner: app_owner
--

GRANT SELECT,USAGE ON SEQUENCE app.game_type_game_type_id_seq TO app_runtime;


--
-- Name: TABLE result; Type: ACL; Schema: app; Owner: app_owner
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE app.result TO app_runtime;


--
-- Name: TABLE session; Type: ACL; Schema: app; Owner: app_owner
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE app.session TO app_runtime;


--
-- Name: SEQUENCE player_player_id_seq; Type: ACL; Schema: app; Owner: app_owner
--

GRANT SELECT,USAGE ON SEQUENCE app.player_player_id_seq TO app_runtime;


--
-- Name: SEQUENCE result_result_id_seq; Type: ACL; Schema: app; Owner: app_owner
--

GRANT SELECT,USAGE ON SEQUENCE app.result_result_id_seq TO app_runtime;


--
-- Name: SEQUENCE session_session_id_seq; Type: ACL; Schema: app; Owner: app_owner
--

GRANT SELECT,USAGE ON SEQUENCE app.session_session_id_seq TO app_runtime;


--
-- Name: TABLE stg_master; Type: ACL; Schema: app; Owner: app_owner
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE app.stg_master TO app_runtime;


--
-- Name: DEFAULT PRIVILEGES FOR SEQUENCES; Type: DEFAULT ACL; Schema: app; Owner: postgres
--

ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA app GRANT SELECT,USAGE ON SEQUENCES TO app_runtime;


--
-- Name: DEFAULT PRIVILEGES FOR TABLES; Type: DEFAULT ACL; Schema: app; Owner: postgres
--

ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA app GRANT SELECT,INSERT,DELETE,UPDATE ON TABLES TO app_runtime;


--
-- PostgreSQL database dump complete
--

\unrestrict ETiPiCsg7meJAx1wmsP0UQWzaQEIVQwZELLiVs6782IazOoFmwAQzxhrDME88Cu

