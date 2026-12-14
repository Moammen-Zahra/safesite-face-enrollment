/* =====================================================================
   SafeSite - AI Construction Site Safety Monitoring System
   SQL Server schema (ERD v4)  -  12 tables, 17 foreign keys

   How to use: run ONCE on a new, empty database (SQL Server 2016 SP1+).
   Order: database -> tables -> indexes -> seed data -> views.

   Notes for the .NET backend
   - "USER" is a reserved word in T-SQL, so the table is [dbo].[USER].
   - SQL Server has no ENUM, so enums are NVARCHAR + CHECK constraints.
   - JSON columns are NVARCHAR(MAX) with an ISJSON() check.
   - No password is seeded here. Create the first Admin from the .NET app
     (hash it with ASP.NET Core PasswordHasher), never with a plain INSERT.
   ===================================================================== */

IF DB_ID(N'SafeSiteDb') IS NULL
    CREATE DATABASE [SafeSiteDb];
GO

USE [SafeSiteDb];
GO

/* ---------------------------------------------------------------------
   1. ACCESS & IDENTITY
   --------------------------------------------------------------------- */

CREATE TABLE dbo.[USER] (
    user_id        INT IDENTITY(1,1) NOT NULL,
    username       NVARCHAR(100)     NOT NULL,
    password_hash  NVARCHAR(255)     NOT NULL,
    role           NVARCHAR(10)      NOT NULL,
    is_active      BIT               NOT NULL CONSTRAINT DF_USER_is_active  DEFAULT (1),
    created_at     DATETIME2(0)      NOT NULL CONSTRAINT DF_USER_created_at DEFAULT (SYSUTCDATETIME()),
    CONSTRAINT PK_USER          PRIMARY KEY (user_id),
    CONSTRAINT UQ_USER_username UNIQUE (username),
    CONSTRAINT CK_USER_role     CHECK (role IN (N'Worker', N'Admin', N'HR'))
);

CREATE TABLE dbo.WORKER (
    worker_id      INT IDENTITY(1,1) NOT NULL,
    user_id        INT               NOT NULL,
    full_name      NVARCHAR(150)     NOT NULL,
    job_title      NVARCHAR(100)     NULL,
    phone          NVARCHAR(30)      NULL,
    status         NVARCHAR(10)      NOT NULL CONSTRAINT DF_WORKER_status        DEFAULT (N'Active'),
    registered_at  DATETIME2(0)      NOT NULL CONSTRAINT DF_WORKER_registered_at DEFAULT (SYSUTCDATETIME()),
    CONSTRAINT PK_WORKER         PRIMARY KEY (worker_id),
    CONSTRAINT UQ_WORKER_user_id UNIQUE (user_id),                 -- makes USER-WORKER a 1:1 relationship
    CONSTRAINT FK_WORKER_USER    FOREIGN KEY (user_id) REFERENCES dbo.[USER](user_id) ON DELETE NO ACTION,
    CONSTRAINT CK_WORKER_status  CHECK (status IN (N'Active', N'Inactive'))
);

CREATE TABLE dbo.FACE_ENCODING (
    face_id        INT IDENTITY(1,1) NOT NULL,
    worker_id      INT               NOT NULL,
    embedding      VARBINARY(MAX)    NOT NULL,                     -- 512-number face vector, store encrypted
    image_path     NVARCHAR(500)     NULL,
    created_at     DATETIME2(0)      NOT NULL CONSTRAINT DF_FACE_created_at DEFAULT (SYSUTCDATETIME()),
    CONSTRAINT PK_FACE_ENCODING        PRIMARY KEY (face_id),
    CONSTRAINT FK_FACE_ENCODING_WORKER FOREIGN KEY (worker_id) REFERENCES dbo.WORKER(worker_id) ON DELETE CASCADE
);

/* ---------------------------------------------------------------------
   2. SITE SETUP
   --------------------------------------------------------------------- */

CREATE TABLE dbo.SITE (
    site_id        INT IDENTITY(1,1) NOT NULL,
    site_name      NVARCHAR(150)     NOT NULL,
    address        NVARCHAR(300)     NULL,
    CONSTRAINT PK_SITE PRIMARY KEY (site_id)
);

CREATE TABLE dbo.CAMERA (
    camera_id      INT IDENTITY(1,1) NOT NULL,
    site_id        INT               NOT NULL,
    camera_name    NVARCHAR(100)     NOT NULL,
    stream_url     NVARCHAR(500)     NOT NULL,
    location_desc  NVARCHAR(200)     NULL,
    status         NVARCHAR(10)      NOT NULL CONSTRAINT DF_CAMERA_status DEFAULT (N'Offline'),
    CONSTRAINT PK_CAMERA        PRIMARY KEY (camera_id),
    CONSTRAINT FK_CAMERA_SITE   FOREIGN KEY (site_id) REFERENCES dbo.SITE(site_id) ON DELETE NO ACTION,
    CONSTRAINT CK_CAMERA_status CHECK (status IN (N'Online', N'Offline'))
);

CREATE TABLE dbo.ZONE (
    zone_id         INT IDENTITY(1,1) NOT NULL,
    camera_id       INT               NOT NULL,
    zone_name       NVARCHAR(100)     NOT NULL,
    zone_type       NVARCHAR(10)      NOT NULL,
    polygon_coords  NVARCHAR(MAX)     NOT NULL,                    -- JSON: points of the polygon on the camera frame
    safe_distance   FLOAT             NULL,                        -- min distance from moving equipment
    CONSTRAINT PK_ZONE        PRIMARY KEY (zone_id),
    CONSTRAINT FK_ZONE_CAMERA FOREIGN KEY (camera_id) REFERENCES dbo.CAMERA(camera_id) ON DELETE NO ACTION,
    CONSTRAINT CK_ZONE_type   CHECK (zone_type IN (N'Restricted', N'Hazardous', N'Equipment')),
    CONSTRAINT CK_ZONE_json   CHECK (ISJSON(polygon_coords) = 1)
);

/* ---------------------------------------------------------------------
   3. AI DETECTION
   --------------------------------------------------------------------- */

CREATE TABLE dbo.TRACK (
    track_id        INT IDENTITY(1,1) NOT NULL,
    tracking_label  INT               NOT NULL,                    -- temporary ID given by the tracker
    camera_id       INT               NOT NULL,
    object_class    NVARCHAR(10)      NOT NULL,
    worker_id       INT               NULL,                        -- filled after face recognition
    first_seen      DATETIME2(3)      NOT NULL,
    last_seen       DATETIME2(3)      NOT NULL,
    CONSTRAINT PK_TRACK            PRIMARY KEY (track_id),
    CONSTRAINT UQ_TRACK_track_cam  UNIQUE (track_id, camera_id),   -- target of the composite FK from DETECTION
    CONSTRAINT FK_TRACK_CAMERA     FOREIGN KEY (camera_id) REFERENCES dbo.CAMERA(camera_id) ON DELETE NO ACTION,
    CONSTRAINT FK_TRACK_WORKER     FOREIGN KEY (worker_id) REFERENCES dbo.WORKER(worker_id) ON DELETE SET NULL,
    CONSTRAINT CK_TRACK_class      CHECK (object_class IN (N'Worker', N'Excavator', N'Crane')),
    CONSTRAINT CK_TRACK_seen       CHECK (last_seen >= first_seen)
);

-- DETECTION and PPE_CHECK grow fastest, so their ids are BIGINT (INT would overflow in months).
CREATE TABLE dbo.DETECTION (
    detection_id   BIGINT IDENTITY(1,1) NOT NULL,
    track_id       INT                  NOT NULL,
    camera_id      INT                  NOT NULL,
    detected_at    DATETIME2(3)         NOT NULL,
    bbox_x         INT                  NOT NULL,
    bbox_y         INT                  NOT NULL,
    bbox_w         INT                  NOT NULL,
    bbox_h         INT                  NOT NULL,
    confidence     FLOAT                NOT NULL,
    frame_path     NVARCHAR(500)        NULL,
    CONSTRAINT PK_DETECTION        PRIMARY KEY (detection_id),
    -- Composite FK: the detection's camera must be the same camera as its track's camera.
    CONSTRAINT FK_DETECTION_TRACK  FOREIGN KEY (track_id, camera_id) REFERENCES dbo.TRACK(track_id, camera_id) ON DELETE NO ACTION,
    CONSTRAINT FK_DETECTION_CAMERA FOREIGN KEY (camera_id) REFERENCES dbo.CAMERA(camera_id) ON DELETE NO ACTION,
    CONSTRAINT CK_DETECTION_conf   CHECK (confidence BETWEEN 0 AND 1),
    CONSTRAINT CK_DETECTION_bbox   CHECK (bbox_w > 0 AND bbox_h > 0)
);

CREATE TABLE dbo.PPE_CHECK (
    check_id       BIGINT IDENTITY(1,1) NOT NULL,
    detection_id   BIGINT               NOT NULL,
    is_compliant   BIT                  NOT NULL,
    checked_at     DATETIME2(3)         NOT NULL CONSTRAINT DF_PPE_CHECK_checked_at DEFAULT (SYSUTCDATETIME()),
    CONSTRAINT PK_PPE_CHECK           PRIMARY KEY (check_id),
    CONSTRAINT FK_PPE_CHECK_DETECTION FOREIGN KEY (detection_id) REFERENCES dbo.DETECTION(detection_id) ON DELETE CASCADE
);

/* ---------------------------------------------------------------------
   4. SAFETY EVENTS
   --------------------------------------------------------------------- */

CREATE TABLE dbo.VIOLATION_TYPE (
    type_id        INT IDENTITY(1,1) NOT NULL,
    type_name      NVARCHAR(100)     NOT NULL,
    category       NVARCHAR(10)      NOT NULL,
    severity       NVARCHAR(10)      NOT NULL,
    CONSTRAINT PK_VIOLATION_TYPE      PRIMARY KEY (type_id),
    CONSTRAINT UQ_VIOLATION_TYPE_name UNIQUE (type_name),
    CONSTRAINT CK_VIOLATION_category  CHECK (category IN (N'PPE', N'Zone', N'Equipment')),
    CONSTRAINT CK_VIOLATION_severity  CHECK (severity IN (N'Low', N'Medium', N'High'))
);

/* SQL Server allows only ONE cascading path between two tables, so two of the
   optional links of ALERT cannot both be SET NULL. Rule used here:
     - check_id               -> SET NULL
     - equipment_detection_id -> NO ACTION (the evidence detection is kept)  */
CREATE TABLE dbo.ALERT (
    alert_id                INT IDENTITY(1,1) NOT NULL,
    worker_id               INT               NULL,                 -- NULL when the worker is not identified
    type_id                 INT               NOT NULL,
    detection_id            BIGINT            NOT NULL,             -- the detection that raised the alert (gives camera and site)
    zone_id                 INT               NULL,
    check_id                BIGINT            NULL,
    equipment_detection_id  BIGINT            NULL,
    detected_at             DATETIME2(3)      NOT NULL,
    evidence_image          NVARCHAR(500)     NULL,
    status                  NVARCHAR(10)      NOT NULL CONSTRAINT DF_ALERT_status DEFAULT (N'New'),
    CONSTRAINT PK_ALERT            PRIMARY KEY (alert_id),
    CONSTRAINT FK_ALERT_WORKER     FOREIGN KEY (worker_id)              REFERENCES dbo.WORKER(worker_id)           ON DELETE SET NULL,
    CONSTRAINT FK_ALERT_TYPE       FOREIGN KEY (type_id)                REFERENCES dbo.VIOLATION_TYPE(type_id)     ON DELETE NO ACTION,
    CONSTRAINT FK_ALERT_DETECTION  FOREIGN KEY (detection_id)           REFERENCES dbo.DETECTION(detection_id)     ON DELETE NO ACTION,
    CONSTRAINT FK_ALERT_ZONE       FOREIGN KEY (zone_id)                REFERENCES dbo.ZONE(zone_id)               ON DELETE SET NULL,
    CONSTRAINT FK_ALERT_PPE_CHECK  FOREIGN KEY (check_id)               REFERENCES dbo.PPE_CHECK(check_id)         ON DELETE SET NULL,
    CONSTRAINT FK_ALERT_EQUIPMENT  FOREIGN KEY (equipment_detection_id) REFERENCES dbo.DETECTION(detection_id)     ON DELETE NO ACTION,
    CONSTRAINT CK_ALERT_status     CHECK (status IN (N'New', N'Reviewed', N'Closed'))
);

/* ---------------------------------------------------------------------
   5. REPORTING
   --------------------------------------------------------------------- */

CREATE TABLE dbo.REPORT (
    report_id      INT IDENTITY(1,1) NOT NULL,
    report_type    NVARCHAR(10)      NOT NULL,
    generated_by   INT               NOT NULL,
    worker_id      INT               NULL,                         -- only for worker reports
    period_start   DATE              NOT NULL,
    period_end     DATE              NOT NULL,
    filters        NVARCHAR(MAX)     NULL,                         -- JSON
    pdf_path       NVARCHAR(500)     NULL,
    generated_at   DATETIME2(0)      NOT NULL CONSTRAINT DF_REPORT_generated_at DEFAULT (SYSUTCDATETIME()),
    CONSTRAINT PK_REPORT           PRIMARY KEY (report_id),
    CONSTRAINT FK_REPORT_USER      FOREIGN KEY (generated_by) REFERENCES dbo.[USER](user_id)   ON DELETE NO ACTION,
    CONSTRAINT FK_REPORT_WORKER    FOREIGN KEY (worker_id)    REFERENCES dbo.WORKER(worker_id) ON DELETE NO ACTION,
    CONSTRAINT CK_REPORT_type      CHECK (report_type IN (N'Periodic', N'Worker')),
    CONSTRAINT CK_REPORT_period    CHECK (period_end >= period_start),
    CONSTRAINT CK_REPORT_worker    CHECK (report_type = N'Periodic' OR worker_id IS NOT NULL),
    CONSTRAINT CK_REPORT_filters   CHECK (filters IS NULL OR ISJSON(filters) = 1)
);
GO

/* ---------------------------------------------------------------------
   6. INDEXES (foreign keys are not indexed automatically in SQL Server)
   --------------------------------------------------------------------- */

CREATE INDEX IX_FACE_ENCODING_worker   ON dbo.FACE_ENCODING (worker_id);
CREATE INDEX IX_CAMERA_site            ON dbo.CAMERA (site_id);
CREATE INDEX IX_ZONE_camera            ON dbo.ZONE (camera_id);
CREATE INDEX IX_TRACK_camera_lastseen  ON dbo.TRACK (camera_id, last_seen);
CREATE INDEX IX_TRACK_worker           ON dbo.TRACK (worker_id);
CREATE INDEX IX_DETECTION_cam_time     ON dbo.DETECTION (camera_id, detected_at);
CREATE INDEX IX_DETECTION_track        ON dbo.DETECTION (track_id);
CREATE INDEX IX_PPE_CHECK_detection    ON dbo.PPE_CHECK (detection_id);
CREATE INDEX IX_PPE_CHECK_status_time  ON dbo.PPE_CHECK (is_compliant, checked_at);
CREATE INDEX IX_ALERT_time             ON dbo.ALERT (detected_at);
CREATE INDEX IX_ALERT_worker_time      ON dbo.ALERT (worker_id, detected_at);
CREATE INDEX IX_ALERT_type             ON dbo.ALERT (type_id);
CREATE INDEX IX_ALERT_detection        ON dbo.ALERT (detection_id);
CREATE INDEX IX_ALERT_equipment        ON dbo.ALERT (equipment_detection_id) WHERE equipment_detection_id IS NOT NULL;
CREATE INDEX IX_ALERT_zone             ON dbo.ALERT (zone_id)  WHERE zone_id  IS NOT NULL;
CREATE INDEX IX_ALERT_check            ON dbo.ALERT (check_id) WHERE check_id IS NOT NULL;
CREATE INDEX IX_REPORT_worker          ON dbo.REPORT (worker_id) WHERE worker_id IS NOT NULL;
CREATE INDEX IX_REPORT_generated_by    ON dbo.REPORT (generated_by);
GO

/* ---------------------------------------------------------------------
   7. SEED DATA (reference table only)
   Severity values are a suggestion; change them to what the team agrees on.
   --------------------------------------------------------------------- */

INSERT INTO dbo.VIOLATION_TYPE (type_name, category, severity)
SELECT v.type_name, v.category, v.severity
FROM (VALUES
    (N'Missing PPE',            N'PPE',       N'Medium'),
    (N'Restricted Area Entry',  N'Zone',      N'High'),
    (N'Hazard Zone Approach',   N'Zone',      N'High'),
    (N'Too Close To Equipment', N'Equipment', N'High')
) AS v(type_name, category, severity)
WHERE NOT EXISTS (SELECT 1 FROM dbo.VIOLATION_TYPE t WHERE t.type_name = v.type_name);
GO

/* ---------------------------------------------------------------------
   8. VIEWS FOR THE DASHBOARD AND REPORTS
   --------------------------------------------------------------------- */

-- One row per alert with everything the dashboard list and the reports need.
-- The camera and site come through ALERT -> DETECTION -> CAMERA -> SITE.
CREATE OR ALTER VIEW dbo.vw_AlertDetails AS
SELECT  a.alert_id,
        a.detected_at,
        a.status,
        a.evidence_image,
        a.worker_id,
        w.full_name      AS worker_name,
        vt.type_id,
        vt.type_name,
        vt.category,
        vt.severity,
        d.camera_id,
        c.camera_name,
        c.location_desc,
        c.site_id,
        s.site_name,
        a.zone_id,
        a.check_id
FROM        dbo.ALERT          a
JOIN        dbo.VIOLATION_TYPE vt ON vt.type_id      = a.type_id
JOIN        dbo.DETECTION      d  ON d.detection_id  = a.detection_id
JOIN        dbo.CAMERA         c  ON c.camera_id     = d.camera_id
JOIN        dbo.SITE           s  ON s.site_id       = c.site_id
LEFT JOIN   dbo.WORKER         w  ON w.worker_id     = a.worker_id;
GO

-- Violations per identified worker. The "repeated" threshold is applied by the API
-- (for example WHERE violation_count >= 3), so it can change without touching the database.
CREATE OR ALTER VIEW dbo.vw_RepeatedViolations AS
SELECT  a.worker_id,
        w.full_name        AS worker_name,
        COUNT(*)           AS violation_count,
        MAX(a.detected_at) AS last_violation_at
FROM        dbo.ALERT  a
JOIN        dbo.WORKER w ON w.worker_id = a.worker_id
GROUP BY    a.worker_id, w.full_name;
GO
