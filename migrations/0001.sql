PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS schema_versions (version INTEGER PRIMARY KEY, applied_at TEXT NOT NULL);
INSERT OR IGNORE INTO schema_versions VALUES (1, strftime('%Y-%m-%dT%H:%M:%fZ','now'));
CREATE TABLE IF NOT EXISTS evidence (
 id TEXT PRIMARY KEY, module_id TEXT NOT NULL, dimension TEXT NOT NULL,
 kind TEXT NOT NULL, title TEXT NOT NULL, locator TEXT NOT NULL, sha256 TEXT NOT NULL,
 recorded_at TEXT NOT NULL, verified_at TEXT NOT NULL, verified_by TEXT NOT NULL,
 method TEXT NOT NULL, visibility TEXT NOT NULL CHECK(visibility IN ('public','client','development'))
);
CREATE TABLE IF NOT EXISTS events (
 sequence INTEGER PRIMARY KEY AUTOINCREMENT, id TEXT UNIQUE NOT NULL,
 occurred_at TEXT NOT NULL, recorded_at TEXT NOT NULL, actor TEXT NOT NULL,
 source TEXT NOT NULL, module_id TEXT NOT NULL, dimension TEXT NOT NULL,
 state TEXT NOT NULL, summary TEXT NOT NULL, visibility TEXT NOT NULL,
 supersedes TEXT UNIQUE REFERENCES events(id), payload_hash TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS event_evidence (
 event_id TEXT NOT NULL REFERENCES events(id), evidence_id TEXT NOT NULL REFERENCES evidence(id),
 PRIMARY KEY(event_id,evidence_id)
);
CREATE TABLE IF NOT EXISTS approvals (
 event_id TEXT PRIMARY KEY REFERENCES events(id), approved_at TEXT NOT NULL, approved_by TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS audit (
 sequence INTEGER PRIMARY KEY AUTOINCREMENT, id TEXT UNIQUE NOT NULL,
 occurred_at TEXT NOT NULL, actor TEXT NOT NULL, action TEXT NOT NULL,
 subject_id TEXT NOT NULL, details TEXT NOT NULL
);
CREATE TRIGGER IF NOT EXISTS events_no_update BEFORE UPDATE ON events BEGIN SELECT RAISE(ABORT,'append_only'); END;
CREATE TRIGGER IF NOT EXISTS events_no_delete BEFORE DELETE ON events BEGIN SELECT RAISE(ABORT,'append_only'); END;
CREATE TRIGGER IF NOT EXISTS evidence_no_update BEFORE UPDATE ON evidence BEGIN SELECT RAISE(ABORT,'append_only'); END;
CREATE TRIGGER IF NOT EXISTS evidence_no_delete BEFORE DELETE ON evidence BEGIN SELECT RAISE(ABORT,'append_only'); END;
CREATE TRIGGER IF NOT EXISTS approvals_no_update BEFORE UPDATE ON approvals BEGIN SELECT RAISE(ABORT,'append_only'); END;
CREATE TRIGGER IF NOT EXISTS approvals_no_delete BEFORE DELETE ON approvals BEGIN SELECT RAISE(ABORT,'append_only'); END;
CREATE TRIGGER IF NOT EXISTS links_no_update BEFORE UPDATE ON event_evidence BEGIN SELECT RAISE(ABORT,'append_only'); END;
CREATE TRIGGER IF NOT EXISTS links_no_delete BEFORE DELETE ON event_evidence BEGIN SELECT RAISE(ABORT,'append_only'); END;
CREATE TRIGGER IF NOT EXISTS audit_no_update BEFORE UPDATE ON audit BEGIN SELECT RAISE(ABORT,'append_only'); END;
CREATE TRIGGER IF NOT EXISTS audit_no_delete BEFORE DELETE ON audit BEGIN SELECT RAISE(ABORT,'append_only'); END;
CREATE INDEX IF NOT EXISTS events_module_dimension ON events(module_id,dimension,sequence);
