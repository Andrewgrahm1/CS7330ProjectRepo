CREATE DATABASE IF NOT EXISTS dbprog;
USE dbprog;

CREATE TABLE `Player` (
  `ID` varchar(8) CHARACTER SET utf8mb3 COLLATE utf8mb3_general_ci NOT NULL,
  `FirstName` varchar(50) CHARACTER SET utf8mb3 COLLATE utf8mb3_general_ci NOT NULL,
  `LastName` varchar(50) CHARACTER SET utf8mb3 COLLATE utf8mb3_general_ci NOT NULL,
  `Gender` varchar(1) CHARACTER SET utf8mb3 COLLATE utf8mb3_general_ci NOT NULL,
  `Birthday` date NOT NULL,
  PRIMARY KEY (`ID`),
  CONSTRAINT `playergender` CHECK ((`Gender` in (_utf8mb3'M',_utf8mb3'F'))),
  CONSTRAINT `playeridlength` CHECK ((char_length(`ID`) = 8))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `MatchType` (
  `MatchTypeID` int NOT NULL,
  `TypeName` varchar(100) CHARACTER SET utf8mb3 COLLATE utf8mb3_general_ci NOT NULL,
  PRIMARY KEY (`MatchTypeID`),
  UNIQUE KEY `uniqueMatchTypeName` (`TypeName`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `Registered` (
  `ID` varchar(8) CHARACTER SET utf8mb3 COLLATE utf8mb3_general_ci NOT NULL,
  `Year` varchar(4) CHARACTER SET utf8mb3 COLLATE utf8mb3_general_ci NOT NULL,
  `City` varchar(50) NOT NULL,
  `State` varchar(50) NOT NULL,
  PRIMARY KEY (`ID`,`Year`),
  CONSTRAINT `fk_playerid` FOREIGN KEY (`ID`) REFERENCES `Player` (`ID`) ON DELETE CASCADE,
  CONSTRAINT `validYearLength` CHECK ((char_length(`Year`) = 4))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `Tournament` (
  `TournamentID` int NOT NULL AUTO_INCREMENT,
  `StartDate` date NOT NULL,
  `EndDate` date NOT NULL,
  `TournamentName` varchar(50) CHARACTER SET utf8mb3 COLLATE utf8mb3_general_ci NOT NULL,
  `City` varchar(50) NOT NULL,
  `State` varchar(50) NOT NULL,
  `Upper_Age` int DEFAULT NULL,
  `Lower_Age` int DEFAULT NULL,
  `GenderRestriction` varchar(1) CHARACTER SET utf8mb3 COLLATE utf8mb3_general_ci DEFAULT NULL,
  `RatingStatus` bit(1) NOT NULL DEFAULT b'0',
  `MatchTypeID` int NOT NULL,
  `StateRestriction` varchar(50) DEFAULT NULL,
  PRIMARY KEY (`TournamentID`),
  UNIQUE KEY `tournament` (`TournamentName`,`StartDate`),
  KEY `fk_tournamentmatchtype` (`MatchTypeID`),
  CONSTRAINT `fk_tournamentmatchtype` FOREIGN KEY (`MatchTypeID`) REFERENCES `MatchType` (`MatchTypeID`),
  CONSTRAINT `agecheck` CHECK ((`Upper_Age` >= `Lower_Age`)),
  CONSTRAINT `datescheck` CHECK ((`EndDate` >= `StartDate`)),
  CONSTRAINT `tournamentgender` CHECK ((`GenderRestriction` in (_utf8mb3'M',_utf8mb3'F'))),
  CONSTRAINT `validlowerage` CHECK ((`Lower_Age` > 0)),
  CONSTRAINT `validupperage` CHECK ((`Upper_Age` > 0))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `CurrentRating` (
  `PlayerID` varchar(8) CHARACTER SET utf8mb3 COLLATE utf8mb3_general_ci NOT NULL,
  `MatchTypeID` int NOT NULL,
  `Rating` int NOT NULL DEFAULT '100',
  PRIMARY KEY (`PlayerID`,`MatchTypeID`),
  KEY `fk_currentratingtype` (`MatchTypeID`),
  CONSTRAINT `fk_currentratingplayer` FOREIGN KEY (`PlayerID`) REFERENCES `Player` (`ID`),
  CONSTRAINT `fk_currentratingtype` FOREIGN KEY (`MatchTypeID`) REFERENCES `MatchType` (`MatchTypeID`),
  CONSTRAINT `chk_currentrating_min` CHECK ((`Rating` >= 10))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `Directors` (
  `PlayerID` varchar(8) CHARACTER SET utf8mb3 COLLATE utf8mb3_general_ci NOT NULL,
  `TournamentID` int NOT NULL,
  `DirectorRole` varchar(50) NOT NULL,
  PRIMARY KEY (`PlayerID`,`TournamentID`),
  KEY `fk_directorstournament` (`TournamentID`),
  CONSTRAINT `fk_directorsplayer` FOREIGN KEY (`PlayerID`) REFERENCES `Player` (`ID`),
  CONSTRAINT `fk_directorstournament` FOREIGN KEY (`TournamentID`) REFERENCES `Tournament` (`TournamentID`),
  CONSTRAINT `directortype` CHECK ((`DirectorRole` in (_utf8mb4'chief',_utf8mb4'assistant')))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `TMatch` (
  `MatchID` int NOT NULL AUTO_INCREMENT,
  `TournamentID` int NOT NULL,
  `HomePlayer` varchar(8) CHARACTER SET utf8mb3 COLLATE utf8mb3_general_ci NOT NULL,
  `RoadPlayer` varchar(8) CHARACTER SET utf8mb3 COLLATE utf8mb3_general_ci NOT NULL,
  `HomePlayerScore` float DEFAULT NULL,
  `RoadPlayerScore` float DEFAULT NULL,
  `MatchOrder` int NOT NULL,
  `MatchDate` date NOT NULL,
  PRIMARY KEY (`MatchID`),
  UNIQUE KEY `uniqueMatchOrder` (`TournamentID`,`MatchOrder`),
  KEY `fk_matchhomeplayer` (`HomePlayer`),
  KEY `fk_matchroadplayer` (`RoadPlayer`),
  CONSTRAINT `fk_matchhomeplayer` FOREIGN KEY (`HomePlayer`) REFERENCES `Player` (`ID`),
  CONSTRAINT `fk_matchroadplayer` FOREIGN KEY (`RoadPlayer`) REFERENCES `Player` (`ID`),
  CONSTRAINT `fk_matchtournament` FOREIGN KEY (`TournamentID`) REFERENCES `Tournament` (`TournamentID`),
  CONSTRAINT `homeplayerscores` CHECK ((`HomePlayerScore` between 0 and 1)),
  CONSTRAINT `playerdiff` CHECK ((`HomePlayer` <> `RoadPlayer`)),
  CONSTRAINT `roadplayerscores` CHECK ((`RoadPlayerScore` between 0 and 1)),
  CONSTRAINT `validCombinedScore` CHECK (((`HomePlayerScore` + `RoadPlayerScore`) = 1)),
  CONSTRAINT `validMatchOrder` CHECK ((`MatchOrder` > 0)),
  CONSTRAINT `validScoreNull` CHECK ((((`HomePlayerScore` is null) and (`RoadPlayerScore` is null)) or ((`HomePlayerScore` is not null) and (`RoadPlayerScore` is not null))))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `RatingHistory` (
  `PlayerID` varchar(8) CHARACTER SET utf8mb3 COLLATE utf8mb3_general_ci NOT NULL,
  `MatchID` int NOT NULL,
  `RatingBefore` int NOT NULL,
  `RatingAfter` int NOT NULL,
  PRIMARY KEY (`PlayerID`,`MatchID`),
  KEY `fk_ratinghistorymatch` (`MatchID`),
  CONSTRAINT `fk_ratinghistorymatch` FOREIGN KEY (`MatchID`) REFERENCES `TMatch` (`MatchID`),
  CONSTRAINT `fk_ratinghistoryplayer` FOREIGN KEY (`PlayerID`) REFERENCES `Player` (`ID`),
  CONSTRAINT `ratinghistory_min` CHECK ((`RatingBefore` >= 10)),
  CONSTRAINT `validRatingAfter` CHECK ((`RatingAfter` >= 10))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
