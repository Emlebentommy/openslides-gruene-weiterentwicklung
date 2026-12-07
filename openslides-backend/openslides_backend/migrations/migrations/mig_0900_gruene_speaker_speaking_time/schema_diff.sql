-- REMOVE SECTION --

-- RENAME SECTION --

-- ADD SECTION --
ALTER TABLE speaker_t
ADD COLUMN gruene_speaking_time integer
CONSTRAINT minimum_speaker_gruene_speaking_time CHECK (
    gruene_speaking_time >= 1
);


-- EDIT SECTION --

-- VIEWS UPDATE SECTION --
DROP VIEW IF EXISTS "speaker";

CREATE VIEW "speaker" AS SELECT * FROM speaker_t;
