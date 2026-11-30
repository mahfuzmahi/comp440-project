DROP DATABASE IF EXISTS comp440_project;
CREATE DATABASE comp440_project;
USE comp440_project;

CREATE TABLE user (
    username VARCHAR(50) PRIMARY KEY,
    password VARCHAR(255) NOT NULL,
    firstName VARCHAR(50) NOT NULL,
    lastName VARCHAR(50) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    phone VARCHAR(20) UNIQUE NOT NULL
);

CREATE TABLE item (
    itemID INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(200) NOT NULL,
    description TEXT NOT NULL,
    datePosted DATE NOT NULL,
    price DECIMAL(10, 2) NOT NULL CHECK (price >= 0),
    seller VARCHAR(50) NOT NULL,
    FOREIGN KEY (seller) REFERENCES user(username) ON DELETE CASCADE
);

CREATE TABLE category (
    categoryName VARCHAR(50) PRIMARY KEY,
    CHECK (categoryName REGEXP '^[a-z]+$')
);

CREATE TABLE item_category (
    itemID INT NOT NULL,
    categoryName VARCHAR(50) NOT NULL,
    PRIMARY KEY (itemID, categoryName),
    FOREIGN KEY (itemID) REFERENCES item(itemID) ON DELETE CASCADE,
    FOREIGN KEY (categoryName) REFERENCES category(categoryName) ON DELETE CASCADE
);

CREATE TABLE review (
    reviewID INT AUTO_INCREMENT PRIMARY KEY,
    itemID INT NOT NULL,
    reviewer VARCHAR(50) NOT NULL,
    rating ENUM('Excellent', 'Good', 'Fair', 'Poor') NOT NULL,
    reviewText TEXT NOT NULL,
    reviewDate DATE NOT NULL,
    UNIQUE (itemID, reviewer),
    FOREIGN KEY (itemID) REFERENCES item(itemID) ON DELETE CASCADE,
    FOREIGN KEY (reviewer) REFERENCES user(username) ON DELETE CASCADE
);

DELIMITER //

-- Enforce max 2 items posted per user per calendar day
CREATE TRIGGER check_daily_post_limit
BEFORE INSERT ON item
FOR EACH ROW
BEGIN
    DECLARE post_count INT;
    SELECT COUNT(*) INTO post_count
    FROM item
    WHERE seller = NEW.seller AND datePosted = NEW.datePosted;

    IF post_count >= 2 THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'daily_post_count: A user may post at most two items per calendar day.';
    END IF;
END //

-- Enforce no self-reviews and max 2 reviews per user per calendar day
CREATE TRIGGER check_review_rules
BEFORE INSERT ON review
FOR EACH ROW
BEGIN
    DECLARE item_seller VARCHAR(50);
    DECLARE review_count INT;

    SELECT seller INTO item_seller
    FROM item
    WHERE itemID = NEW.itemID;

    IF item_seller = NEW.reviewer THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'A user cannot review their own item.';
    END IF;

    SELECT COUNT(*) INTO review_count
    FROM review
    WHERE reviewer = NEW.reviewer AND reviewDate = NEW.reviewDate;

    IF review_count >= 2 THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'daily_review_count: A user may submit at most two reviews per calendar day.';
    END IF;
END //

-- Enforce review immutability (once submitted, a review cannot be modified)
CREATE TRIGGER prevent_review_update
BEFORE UPDATE ON review
FOR EACH ROW
BEGIN
    SIGNAL SQLSTATE '45000'
    SET MESSAGE_TEXT = 'Reviews cannot be modified once submitted.';
END //

DELIMITER ;