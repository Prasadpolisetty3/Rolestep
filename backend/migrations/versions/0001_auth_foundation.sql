-- Rolestep authentication foundation, SQL Server only.
-- Apply only to a dedicated Rolestep development/test database, never master.
-- This script is repeatable: it creates each object only when absent.
SET XACT_ABORT ON;
IF DB_NAME() = N'master'
    THROW 51000, 'Refusing to create Rolestep authentication objects in master.', 1;

IF OBJECT_ID(N'dbo.user_accounts', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.user_accounts (
        user_id UNIQUEIDENTIFIER NOT NULL
            CONSTRAINT df_user_accounts_user_id DEFAULT NEWID(),
        email_normalized NVARCHAR(320) NOT NULL,
        password_hash NVARCHAR(255) NULL,
        account_status NVARCHAR(20) NOT NULL
            CONSTRAINT df_user_accounts_status DEFAULT N'pending',
        email_verified_at DATETIME2(3) NULL,
        created_at DATETIME2(3) NOT NULL
            CONSTRAINT df_user_accounts_created DEFAULT SYSUTCDATETIME(),
        updated_at DATETIME2(3) NOT NULL
            CONSTRAINT df_user_accounts_updated DEFAULT SYSUTCDATETIME(),
        last_login_at DATETIME2(3) NULL,
        closed_at DATETIME2(3) NULL,
        row_version ROWVERSION NOT NULL,
        CONSTRAINT pk_user_accounts PRIMARY KEY (user_id),
        CONSTRAINT uq_user_accounts_email_normalized UNIQUE (email_normalized),
        CONSTRAINT ck_user_accounts_status
            CHECK (account_status IN (N'pending', N'active', N'suspended', N'closed')),
        CONSTRAINT ck_user_accounts_active_requires_verification
            CHECK (account_status <> N'active' OR email_verified_at IS NOT NULL)
    );
END;

IF COL_LENGTH(N'dbo.user_accounts', N'email_normalized') IS NULL
    THROW 51001, 'dbo.user_accounts exists but does not match the Rolestep schema.', 1;
IF COL_LENGTH(N'dbo.user_accounts', N'password_hash') IS NULL
    THROW 51001, 'dbo.user_accounts exists but does not match the Rolestep schema.', 1;
IF COL_LENGTH(N'dbo.user_accounts', N'account_status') IS NULL
    THROW 51001, 'dbo.user_accounts exists but does not match the Rolestep schema.', 1;
IF COL_LENGTH(N'dbo.user_accounts', N'email_verified_at') IS NULL
    THROW 51001, 'dbo.user_accounts exists but does not match the Rolestep schema.', 1;
IF NOT EXISTS (
    SELECT 1
    FROM sys.indexes i
    WHERE i.object_id = OBJECT_ID(N'dbo.user_accounts')
      AND i.is_unique = 1
      AND 1 = (
          SELECT COUNT(*) FROM sys.index_columns ic
          WHERE ic.object_id = i.object_id
            AND ic.index_id = i.index_id
            AND ic.is_included_column = 0
      )
      AND EXISTS (
          SELECT 1 FROM sys.index_columns ic
          JOIN sys.columns c ON c.object_id = ic.object_id AND c.column_id = ic.column_id
          WHERE ic.object_id = i.object_id AND ic.index_id = i.index_id
            AND ic.key_ordinal = 1 AND c.name = N'email_normalized'
      )
)
    CREATE UNIQUE INDEX uq_user_accounts_email_normalized_idx
        ON dbo.user_accounts(email_normalized);

IF OBJECT_ID(N'dbo.auth_verification_challenges', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.auth_verification_challenges (
        challenge_id UNIQUEIDENTIFIER NOT NULL
            CONSTRAINT df_auth_challenges_id DEFAULT NEWID(),
        user_id UNIQUEIDENTIFIER NOT NULL,
        purpose NVARCHAR(40) NOT NULL
            CONSTRAINT df_auth_challenges_purpose DEFAULT N'email_verification',
        token_hash VARBINARY(32) NOT NULL,
        created_at DATETIME2(3) NOT NULL
            CONSTRAINT df_auth_challenges_created DEFAULT SYSUTCDATETIME(),
        expires_at DATETIME2(3) NOT NULL,
        consumed_at DATETIME2(3) NULL,
        attempt_count INT NOT NULL CONSTRAINT df_auth_challenges_attempts DEFAULT 0,
        CONSTRAINT pk_auth_verification_challenges PRIMARY KEY (challenge_id),
        CONSTRAINT uq_auth_challenges_token_hash UNIQUE (token_hash),
        CONSTRAINT ck_auth_challenge_purpose CHECK (purpose = N'email_verification'),
        CONSTRAINT ck_auth_challenge_attempt_count CHECK (attempt_count >= 0),
        CONSTRAINT fk_auth_challenges_user FOREIGN KEY (user_id)
            REFERENCES dbo.user_accounts(user_id) ON DELETE NO ACTION
    );
END;

IF COL_LENGTH(N'dbo.auth_verification_challenges', N'token_hash') IS NULL
    THROW 51002, 'dbo.auth_verification_challenges exists but is incomplete.', 1;
IF COL_LENGTH(N'dbo.auth_verification_challenges', N'expires_at') IS NULL
    THROW 51002, 'dbo.auth_verification_challenges exists but is incomplete.', 1;

IF NOT EXISTS (
    SELECT 1 FROM sys.indexes
    WHERE object_id = OBJECT_ID(N'dbo.auth_verification_challenges')
      AND name = N'ix_auth_challenges_user_purpose_expiry'
)
    CREATE INDEX ix_auth_challenges_user_purpose_expiry
        ON dbo.auth_verification_challenges(user_id, purpose, expires_at);
