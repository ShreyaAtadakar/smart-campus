CREATE DATABASE smart_campus_db;

USE smart_campus_db;

SHOW DATABASES;

CREATE TABLE `USER` (
    User_ID INT AUTO_INCREMENT PRIMARY KEY,
    Name VARCHAR(100) NOT NULL,
    Email VARCHAR(120) NOT NULL UNIQUE,
    Password_Hash VARCHAR(255) NOT NULL,
    Role VARCHAR(20) NOT NULL,

    CHECK (Role IN ('Student', 'Faculty', 'Admin'))
);

SHOW TABLES;

DESCRIBE `USER`;

CREATE TABLE ROOM (
    Room_ID INT AUTO_INCREMENT PRIMARY KEY,
    Room_Name VARCHAR(100) NOT NULL,
    Room_Type VARCHAR(30) NOT NULL,
    Capacity INT NOT NULL,
    Location VARCHAR(150) NOT NULL,

    CHECK (Capacity > 0),
    CHECK (Room_Type IN ('Classroom', 'Laboratory'))
);

SHOW TABLES;

DESCRIBE ROOM;

CREATE TABLE `RESOURCE` (
    Resource_ID INT AUTO_INCREMENT PRIMARY KEY,
    Resource_Name VARCHAR(100) NOT NULL,
    Resource_Type VARCHAR(50) NOT NULL,
    Status VARCHAR(30) NOT NULL DEFAULT 'Available',
    Room_ID INT NOT NULL,

    CONSTRAINT fk_resource_room
        FOREIGN KEY (Room_ID)
        REFERENCES ROOM(Room_ID)
        ON DELETE RESTRICT
        ON UPDATE CASCADE,

    CHECK (Status IN ('Available', 'Under Maintenance', 'Retired'))
);

CREATE TABLE BOOKING (
    Booking_ID INT AUTO_INCREMENT PRIMARY KEY,
    User_ID INT NOT NULL,
    Room_ID INT NULL,
    Resource_ID INT NULL,
    Booking_Date DATE NOT NULL,
    Start_Time TIME NOT NULL,
    End_Time TIME NOT NULL,
    Booking_Status VARCHAR(20) NOT NULL DEFAULT 'Pending',

    CONSTRAINT fk_booking_user
        FOREIGN KEY (User_ID)
        REFERENCES `USER`(User_ID),

    CONSTRAINT fk_booking_room
        FOREIGN KEY (Room_ID)
        REFERENCES ROOM(Room_ID),

    CONSTRAINT fk_booking_resource
        FOREIGN KEY (Resource_ID)
        REFERENCES `RESOURCE`(Resource_ID),

    CHECK (
        (Room_ID IS NOT NULL AND Resource_ID IS NULL)
        OR
        (Room_ID IS NULL AND Resource_ID IS NOT NULL)
    ),

    CHECK (End_Time > Start_Time),

    CHECK (Booking_Status IN
        ('Pending', 'Approved', 'Rejected', 'Cancelled', 'Completed'))
);

CREATE TABLE MAINTENANCE_TICKET (
    Ticket_ID INT AUTO_INCREMENT PRIMARY KEY,
    User_ID INT NOT NULL,
    Room_ID INT NULL,
    Resource_ID INT NULL,
    Issue_Description TEXT NOT NULL,
    Priority VARCHAR(20) NOT NULL DEFAULT 'Medium',
    Ticket_Status VARCHAR(20) NOT NULL DEFAULT 'Open',
    Reported_Date DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_ticket_user
        FOREIGN KEY (User_ID)
        REFERENCES `USER`(User_ID),

    CONSTRAINT fk_ticket_room
        FOREIGN KEY (Room_ID)
        REFERENCES ROOM(Room_ID),

    CONSTRAINT fk_ticket_resource
        FOREIGN KEY (Resource_ID)
        REFERENCES `RESOURCE`(Resource_ID),

    CHECK (
        (Room_ID IS NOT NULL AND Resource_ID IS NULL)
        OR
        (Room_ID IS NULL AND Resource_ID IS NOT NULL)
    ),

    CHECK (Priority IN ('Low', 'Medium', 'High', 'Critical')),

    CHECK (Ticket_Status IN ('Open', 'In Progress', 'Resolved'))
);

SHOW TABLES;

SHOW CREATE TABLE BOOKING;

INSERT INTO ROOM (Room_Name, Room_Type, Capacity, Location)
VALUES
('Computer Lab 1', 'Laboratory', 40, 'Block A, First Floor'),
('Seminar Hall', 'Classroom', 100, 'Block B, Ground Floor'),
('Physics Lab', 'Laboratory', 30, 'Block C, Second Floor');

INSERT INTO `RESOURCE`
(Resource_Name, Resource_Type, Status, Room_ID)
VALUES
('Dell Desktop', 'Computer', 'Available', 1),
('Projector 1', 'Projector', 'Available', 2),
('Oscilloscope', 'Lab Equipment', 'Under Maintenance', 3);

INSERT INTO `USER`
(Name, Email, Password_Hash, Role)
VALUES
('Admin User', 'admin@campus.com', 'TEMP_HASH_1', 'Admin'),
('Rahul Student', 'rahul@campus.com', 'TEMP_HASH_2', 'Student'),
('Priya Faculty', 'priya@campus.com', 'TEMP_HASH_3', 'Faculty');

INSERT INTO BOOKING
(User_ID, Room_ID, Resource_ID, Booking_Date,
 Start_Time, End_Time, Booking_Status)
VALUES
(2, 1, NULL, '2026-12-15',
 '10:00:00', '11:00:00', 'Pending');
 
INSERT INTO MAINTENANCE_TICKET
(User_ID, Room_ID, Resource_ID, Issue_Description, Priority)
VALUES
(3, NULL, 3, 'Oscilloscope is not functioning properly', 'High');

SELECT * FROM `USER`;

SELECT * FROM ROOM;

SELECT * FROM `RESOURCE`;

SELECT * FROM BOOKING;

SELECT * FROM MAINTENANCE_TICKET;

SELECT User_ID, Name, Email, Role
FROM `USER`;

SELECT * FROM ROOM;

SELECT * FROM `RESOURCE`;

SELECT
    b.Booking_ID,
    u.Name,
    COALESCE(r.Room_Name, res.Resource_Name) AS Booked_Item,
    b.Booking_Date,
    b.Start_Time,
    b.End_Time,
    b.Booking_Status
FROM BOOKING b
JOIN `USER` u ON b.User_ID = u.User_ID
LEFT JOIN ROOM r ON b.Room_ID = r.Room_ID
LEFT JOIN `RESOURCE` res ON b.Resource_ID = res.Resource_ID;

SELECT
    t.Ticket_ID,
    u.Name,
    t.Issue_Description,
    t.Priority,
    t.Ticket_Status,
    t.Reported_Date
FROM MAINTENANCE_TICKET t
JOIN `USER` u ON t.User_ID = u.User_ID;

SELECT 'USER' AS Table_Name, COUNT(*) AS Total
FROM `USER`

UNION ALL

SELECT 'ROOM', COUNT(*) FROM ROOM

UNION ALL

SELECT 'RESOURCE', COUNT(*) FROM `RESOURCE`

UNION ALL

SELECT 'BOOKING', COUNT(*) FROM BOOKING

UNION ALL

SELECT 'MAINTENANCE_TICKET', COUNT(*)
FROM MAINTENANCE_TICKET;

SELECT b.Booking_ID, u.Name, COALESCE(r.Room_Name, s.Resource_Name) AS Item,
       b.Booking_Date, b.Start_Time, b.End_Time, b.Booking_Status
FROM BOOKING b
JOIN `USER` u ON b.User_ID = u.User_ID
LEFT JOIN ROOM r ON b.Room_ID = r.Room_ID
LEFT JOIN `RESOURCE` s ON b.Resource_ID = s.Resource_ID
ORDER BY b.Booking_ID;

SELECT r.Room_Name, COUNT(s.Resource_ID) AS Total_Resources
FROM ROOM r LEFT JOIN `RESOURCE` s ON r.Room_ID = s.Room_ID
GROUP BY r.Room_ID, r.Room_Name;

SELECT Name, Role FROM `USER`
WHERE User_ID IN (SELECT User_ID FROM MAINTENANCE_TICKET
                  WHERE Priority = 'High');

