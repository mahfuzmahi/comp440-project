# COMP440 Project - Online Marketplace (Phase 2)

**Team 2**
- Mahfuz Ahmed
- Fardad Ahmed

**Phase 1 Demo Video:** [Click here](https://youtu.be/DyyGSjd9ZS8)  
**Phase 2 Demo Video:** [Click here](https://youtu.be/g-uDqgIpyfM)

## Project Structure

```
comp440-project/
├── main.py         # starts the app and shows the home page
├── auth.py         # sign up and login
├── items.py        # add items, change price, delete items
├── categories.py   # add or remove categories, search by category
├── reviews.py      # write reviews and see an item's reviews
├── queries.py      # the six queries from Part 6
├── validation.py   # checks for price and category input
├── ui.py           # small helpers for labels, fields and tables
├── database.py     # connects to MySQL
├── schema.sql      # creates the database, tables and triggers
├── config.py*      # MySQL login settings
└── README.md
```

\* `config.py` isn't included in the repo since it holds your MySQL password. See Setup Instructions for how to make it.

## Setup Instructions

### 1. Database Initialization
1. Open MySQL Workbench.
2. Open the included `schema.sql` file.
3. Run the script to generate the `comp440_project` database, all five tables (`user`, `item`, `category`, `item_category`, `review`), and the business-rule triggers.

### 2. Database Configuration
1. Create a new file named `config.py` in the root folder of this project.
2. Paste the following configuration block into the file and replace the placeholder with your local MySQL root password:
   ```python
   db_config = {
       'host': 'localhost',
       'user': 'root',
       'password': '[ENTER_YOUR_LOCAL_MYSQL_PASSWORD_HERE]', 
       'database': 'comp440_project'
   }
   ```

### 3. Install Dependencies
```bash
pip install mysql-connector-python bcrypt
```

### 4. Run Application
```bash
python main.py
```

## Business Rule Enforcement

Whenever possible, business rules are enforced directly at the database level in `schema.sql` using primary keys, foreign keys, `UNIQUE` constraints, `CHECK` constraints, `ENUM` types, and triggers. Rules that cannot be reasonably enforced in MySQL alone (such as requiring at least one child category row upon item insertion or checking the active logged-in session) are enforced in the Python application layer.

| Business Rule | Enforced In | How It Is Enforced |
| :--- | :--- | :--- |
| **Unique username, email, and phone** | Database | `PRIMARY KEY (username)`, `UNIQUE (email)`, and `UNIQUE (phone)` on `user`. |
| **Only registered users can post and review items** | Database | Foreign keys `item.seller -> user(username)` and `review.reviewer -> user(username)`. |
| **At most 2 items posted per user per calendar day** | Database | `BEFORE INSERT` trigger `check_daily_post_limit` on `item` counts same-day posts and raises `SQLSTATE '45000'`. |
| **At most 2 reviews submitted per user per calendar day** | Database | `BEFORE INSERT` trigger `check_review_rules` on `review` counts same-day reviews and raises `SQLSTATE '45000'`. |
| **At most 1 review per user per item** | Database | Composite `UNIQUE (itemID, reviewer)` constraint on `review`. |
| **A user cannot review their own item** | Database | `BEFORE INSERT` trigger `check_review_rules` compares `item.seller` against `NEW.reviewer` and raises `SQLSTATE '45000'`. |
| **Review rating must be `Excellent`, `Good`, `Fair`, or `Poor`** | Database | `ENUM('Excellent', 'Good', 'Fair', 'Poor') NOT NULL` on `review.rating`. |
| **Reviews cannot be modified after submission** | Database | `BEFORE UPDATE` trigger `prevent_review_update` blocks all `UPDATE` operations on `review`. |
| **An item may receive zero or many reviews** | Database | Foreign key `review.itemID -> item(itemID)` allows zero or multiple reviews per item with no minimum constraint. |
| **Categories must be a single lowercase word** | Database | `CHECK (categoryName REGEXP '^[a-z]+$')` on `category`. |
| **Valid, non-negative item prices** | Database | `DECIMAL(10, 2) NOT NULL CHECK (price >= 0)` on `item.price`. |
| **Each item must belong to at least 1 category** | Application | MySQL does not support deferred constraints to require a child row in `item_category` during `INSERT INTO item`. `items.py` inserts the item and its initial categories together inside a single transaction, and `categories.py` blocks removing an item's last remaining category. |
| **Users can only update/delete their own items and categories** | Application | `items.py` restricts `UPDATE` and `DELETE` queries with `WHERE seller = current_user`, and `categories.py` verifies ownership via `SELECT seller ... FOR UPDATE` before adding or removing categories. |