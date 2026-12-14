# Chess Tournament Database

This Repository is for CS 7330 Group 11 project by Andrew Graham, Arati Kakde, Emmanuel Layade, Sebastian Hahsler
The program is used for registering chess players, scheduling tournament matches, recording scores, and updating ratings. Streamlit provides the browser interface. MySQL stores the data in a AWS RDS so it remains available after the app closes.

## Install and run

You will need Python 3.11 or newer, MySQL Server 8.0, and a copy of this repository. MySQL Workbench is recommended to connect to the MySQL Server ensure the server is installed and running.

1. Clone the repository and install the Python Packages. Run the following commands in a terminal

```bash
git clone https://github.com/Andrewgrahm1/CS7330ProjectRepo.git
cd CS7330ProjectRepo/Startup
pip install -r requirements.txt
```

2. In MySQL Workbench, connect to your server and run the SQL scripts in the schema.sql file. This should create the dbprog database and all eight tables that stores the app's data.

3. Change the name of the file config.example.ini -> config.ini and fill in your MySQL host, username, and password. The file should already be configured to run on port 3306 and use the database dbprog. Keep the config.ini in the Gui/ directory.

4. Navigate to the root directory and run the following bash program to start the app

```bash
streamlit run Gui/app.py
```

5. To try the app with sample records to ensure everything is working correctly, use the Validate Hydration Files button on the home page to confirm everything is working. Additionally use the Test Database Connection Button to ensure the Gui can reach the dbprog.

## User Manual

- **Home**
  - Application Status - Show current statuses of Gui and connection to database.
  - Database Connection - Button to attempt a live connection to database.
  - Reset Database - Button to Validate Hydration Files and when validated can reset the data for the database using the CSV files as a baseline.

- **Player**
  - Player Search - Able to search player to view by Player ID or Player Name (First and Last) or both.
  - Register a New Player - Able to register a new player using 8 digit Player ID and initial Registration Information.
  - Re-register - Able to modify a players registration information for a year.
  - Add Registration - Able to add additional registrations for a player for previous or additional years.

- **Ratings**
  - View Ratings - Able to view historical player ratings.
  - Update Ratings - Able to select a Tournament and fill in or remove any additional matches without result. Finally update any ratings for the tournament.

- **Tournament**
  - Tournament Search - Able to search a Tournament by name, city, state, and data range. Additionally display tournament matches and standings.
  - Create Tournament - Able to create a tournament using tournament name, date range, city, state, chief director, match type, and restrictions. **Tournament must be created first before match section**
  - Assign Directors - Able to choose a tournament and assign chief or assistant directors and view already assigned directors to a tournament.
  - Match Types - Able to view and create new match types of tournaments.

- **Match**
  - View Matches - Able to select a tournament and view the matches for the tournament
  - View Head to Head - Able to put in 1 or both players and search all matches that player(s) will be participating in
  - Add Match - Able to create a match using home and road player IDs and match date. Additionally you have the option to put in float result into the record. Finally at the bottom it displays all current matches in the tournament.
  - Update Match - Able to select a tournament and update any incomplete matches in the tournament.

Once user is ready to stop using the Gui they can go back into the console and press CTRL + C to stop the app.
