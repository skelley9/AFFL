# 2026 regular season, transcribed from the ESPN schedule screenshots (one list per team, weeks 1-13).
# Each entry: (opponent team code, points for, points against, result shown on screen)
TEAMS = {
    'SBH': ('Seamus Kelley', 'Straight Bronze Homie'),
    'KMG': ('Finn Kelley', 'Kiss Mahomes Goodnight 2.5'),
    'STC': ('Colin Ridge', 'STEEZE Country'),
    'T100': ('Nevin Kelley', 'Team \U0001F4AF'),
    'HUR': ('Chris Martin', 'Hurricane Redskins'),
    'TOR': ('Ryan Kelly', 'Toronto Kings'),
    'BUG': ('Bernardo Costa', 'Bugatti Veyron'),
    'BYE': ('Jackson Kelley', 'Bye! See You Next Year'),
    'RUD': ('Matthew Hennessey', 'Rudolph Realm'),
    'BOX': ('Danny Quinn', 'The Boxer Browns'),
    'GRU': ('PJ Hennessey', 'Gruden Grinders'),
    'STE': ('Brandon Walsh', 'STEEZE enthusiasts'),
}
SCHED = {
    'SBH': [('TOR',161,57,'W'),('BOX',103,112,'L'),('RUD',75,91,'L'),('BYE',94,83,'W'),('KMG',105,116,'L'),('HUR',111,74,'W'),('BUG',86,73,'W'),('STC',109,119,'L'),('STE',106,68,'W'),('BOX',110,111,'L'),('BYE',117,89,'W'),('T100',96,128,'L'),('GRU',112,114,'L')],
    'KMG': [('BYE',61,134,'L'),('GRU',111,42,'W'),('T100',82,83,'L'),('BUG',126,82,'W'),('SBH',116,105,'W'),('STE',115,88,'W'),('STC',57,103,'L'),('HUR',66,102,'L'),('BOX',86,104,'L'),('GRU',94,63,'W'),('BUG',74,144,'L'),('RUD',83,73,'W'),('TOR',81,73,'W')],
    'STC': [('RUD',83,83,'T'),('BUG',52,132,'L'),('HUR',76,104,'L'),('BOX',76,102,'L'),('GRU',115,75,'W'),('T100',33,50,'L'),('KMG',103,57,'W'),('SBH',119,109,'W'),('RUD',99,95,'W'),('TOR',118,110,'W'),('STE',105,92,'W'),('HUR',85,136,'L'),('BYE',85,71,'W')],
    'T100': [('BOX',118,121,'L'),('STE',68,89,'L'),('KMG',83,82,'W'),('GRU',92,112,'L'),('BUG',95,86,'W'),('STC',50,33,'W'),('RUD',107,76,'W'),('TOR',89,84,'W'),('BYE',97,88,'W'),('STE',104,99,'W'),('HUR',74,79,'L'),('SBH',128,96,'W'),('BOX',56,85,'L')],
    'HUR': [('GRU',79,85,'L'),('TOR',87,68,'W'),('STC',104,76,'W'),('STE',92,70,'W'),('BYE',152,93,'W'),('SBH',74,111,'L'),('BOX',104,106,'L'),('KMG',102,66,'W'),('TOR',105,59,'W'),('RUD',98,86,'W'),('T100',79,74,'W'),('STC',136,85,'W'),('BUG',113,117,'L')],
    'TOR': [('SBH',57,161,'L'),('HUR',68,87,'L'),('BUG',92,111,'L'),('RUD',146,91,'W'),('STE',127,107,'W'),('BYE',79,52,'W'),('GRU',94,74,'W'),('T100',84,89,'L'),('HUR',59,105,'L'),('STC',110,118,'L'),('RUD',70,79,'L'),('BOX',115,137,'L'),('KMG',73,81,'L')],
    'BUG': [('STE',91,144,'L'),('STC',132,52,'W'),('TOR',111,92,'W'),('KMG',82,126,'L'),('T100',86,95,'L'),('BOX',100,109,'L'),('SBH',73,86,'L'),('RUD',128,86,'W'),('GRU',121,102,'W'),('BYE',171,67,'W'),('KMG',144,74,'W'),('STE',114,68,'W'),('HUR',117,113,'W')],
    'BYE': [('KMG',134,61,'W'),('RUD',90,111,'L'),('GRU',81,116,'L'),('SBH',83,94,'L'),('HUR',93,152,'L'),('TOR',52,79,'L'),('STE',137,77,'W'),('BOX',75,138,'L'),('T100',88,97,'L'),('BUG',67,171,'L'),('SBH',89,117,'L'),('GRU',139,92,'W'),('STC',71,85,'L')],
    'RUD': [('STC',83,83,'T'),('BYE',111,90,'W'),('SBH',91,75,'W'),('TOR',91,146,'L'),('BOX',145,129,'W'),('GRU',75,75,'T'),('T100',76,107,'L'),('BUG',86,128,'L'),('STC',95,99,'L'),('HUR',86,98,'L'),('TOR',79,70,'W'),('KMG',73,83,'L'),('STE',93,74,'W')],
    'BOX': [('T100',121,118,'W'),('SBH',112,103,'W'),('STE',119,64,'W'),('STC',102,76,'W'),('RUD',129,145,'L'),('BUG',109,100,'W'),('HUR',106,104,'W'),('BYE',138,75,'W'),('KMG',104,86,'W'),('SBH',111,110,'W'),('GRU',86,63,'W'),('TOR',137,115,'W'),('T100',85,56,'W')],
    'GRU': [('HUR',85,79,'W'),('KMG',42,111,'L'),('BYE',116,81,'W'),('T100',112,92,'W'),('STC',75,115,'L'),('RUD',75,75,'T'),('TOR',74,94,'L'),('STE',75,106,'L'),('BUG',102,121,'L'),('KMG',63,94,'L'),('BOX',63,86,'L'),('BYE',92,139,'L'),('SBH',114,112,'W')],
    'STE': [('BUG',144,91,'W'),('T100',89,68,'W'),('BOX',64,119,'L'),('HUR',70,92,'L'),('TOR',107,127,'L'),('KMG',88,115,'L'),('BYE',77,137,'L'),('GRU',106,75,'W'),('SBH',68,106,'L'),('T100',99,104,'L'),('STC',92,105,'L'),('BUG',68,114,'L'),('RUD',74,93,'L')],
}
# Standings screenshot: record and points; seeds settled with the user (ties broken by points for)
STANDINGS = {
    'BOX': (12,1,0,1459,1215,1), 'HUR': (9,4,0,1325,1096,2), 'BUG': (8,5,0,1470,1214,3), 'T100': (8,5,0,1161,1130,4),
    'STC': (7,5,1,1149,1216,5), 'KMG': (7,6,0,1152,1196,6), 'SBH': (6,7,0,1385,1235,7), 'RUD': (5,6,2,1184,1257,8),
    'GRU': (4,8,1,1088,1305,9), 'TOR': (4,9,0,1174,1292,10), 'BYE': (3,10,0,1199,1390,11), 'STE': (3,10,0,1146,1346,12),
}
# streaks shown on the standings screenshot (a 5th independent check)
STREAKS = {'BOX':'W8','HUR':'L1','BUG':'W6','T100':'L1','STC':'W1','KMG':'W2','SBH':'L2','RUD':'W1','GRU':'W1','TOR':'L6','BYE':'L1','STE':'L5'}
# clinch markers on the standings screenshot: z clinched a bye, x clinched a playoff spot, e eliminated
CLINCH = {'BOX':'z','HUR':'z','BUG':'z','T100':'z','STC':'z','KMG':'z','SBH':'x','RUD':'x','GRU':'x','TOR':'x','BYE':'e','STE':'e'}
