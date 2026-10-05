# COMP440 Project - Phase 1

**Team 2**
- Mahfuz Ahmed
- Fardad Ahmed

**Demo Video:** [Click here](https://youtu.be/DyyGSjd9ZS8)

## Setup Instructions

### 1. Database Initialization
1. Open MySQL Workbench.
2. Open the included `schema.sql` file.
3. Run the script to generate the `comp440_project` database and the `user` table.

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
### 3. Install Dependencies
```bash
pip install mysql-connector-python bcrypt
```
### 4. Run Application
```bash
python main.py
```


