--  Hacky "Truncate" for the LogUser table
delete from dbo.LogUser
where UserID > 0

insert dbo.LogUser (Username, Passkey, email)
    VALUES 
    ('ridley.scoot', 'sdkjfgha9012', 'ridley.scoot@gmail.com'),
    ('squigly_bob', 'sd.kj-12-', 'squigly_bob@gmail.com')

select * from dbo.LogUser
