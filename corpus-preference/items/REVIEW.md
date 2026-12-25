# Preference requests, for review

The 48 requests (VENUE_EVALS_PLAN.md §4.1), each as both conditions send it: the question, then the data as a CSV block. Made by `make.py`, which has the Polars code for each extract. Model-drafted (Claude Opus 5), 2026-12-24.

## small and flat: ≤ 5 rows, ≤ 4 columns, no structure

### checkout_conversions (4 rows, 3 columns; data/ab_test_results.csv)

````
Here are the results of our checkout-page test. Show me how many users each version had and how many of them converted.

```csv
variant,users,conversions
Control,50000,2345
Test A,50000,2678
Test B,50000,2234
Test C,50000,2890
```
````

### slowest_endpoints (5 rows, 3 columns; data/api_latency.csv)

````
List our five slowest API endpoints by average response time.

```csv
endpoint,method,avg_ms
/api/upload,POST,1243
/api/analytics,GET,678
/api/search,GET,234
/api/auth/login,POST,156
/api/users,GET,45
```
````

### repo_stars (5 rows, 3 columns; data/github_repos.csv)

````
Show me the five most-starred projects here, with their language and star count.

```csv
repo,language,stars
pandas,Python,38934
polars,Rust,23456
duckdb,C++,15234
plotly.py,Python,13456
quarto-cli,TypeScript,8234
```
````

### region_growth (5 rows, 3 columns; data/sales_trends.csv)

````
Show each sales region's revenue this quarter and its growth on the same quarter last year.

```csv
region,current_quarter,yoy_growth
North,245000,0.127
South,189000,-0.043
East,312000,0.185
West,276000,0.098
Central,198000,0.056
```
````

### pizza_types (4 rows, 2 columns; data/pizzaplace.csv)

````
How many pizzas of each type did the pizza place sell in 2015?

```csv
type,pizzas_sold
classic,14888
supreme,11987
veggie,11649
chicken,11050
```
````

### pizza_busy_hours (3 rows, 2 columns; data/pizzaplace.csv)

````
What were the pizza place's three busiest hours of the day in 2015, by pizzas sold?

```csv
hour,pizzas_sold
12,6776
13,6413
18,5417
```
````

### ontario_largest (5 rows, 2 columns; data/towny.csv)

````
Which five Ontario municipalities had the most people in the 2021 census?

```csv
name,population_2021
Toronto,2794356
Ottawa,1017449
Mississauga,717961
Brampton,656480
Hamilton,569353
```
````

### nordic_populations (5 rows, 2 columns; data/countrypops.csv)

````
How many people lived in each of the Nordic countries in 2022?

```csv
country_name,population
Sweden,10486941
Denmark,5903037
Finland,5556880
Norway,5457127
Iceland,381900
```
````

### most_powerful_cars (4 rows, 3 columns; data/gtcars.csv)

````
Which four cars in this list have the most horsepower?

```csv
mfr,model,hp
Ferrari,LaFerrari,949
Ferrari,F12Berlinetta,731
Lamborghini,Aventador,700
Ferrari,GTC4Lusso,680
```
````

### best_coffee (5 rows, 4 columns; data/coffee_ratings.csv)

````
Show me the five best-rated drinks, with the shop and how many votes each rating has.

```csv
shop,drink,rating,votes
Four Barrel,Espresso,4.9,789
Stumptown,Pour Over,4.9,567
Ritual,Cappuccino,4.9,345
Philz,Mint Mojito,4.8,1234
Blue Bottle,Espresso,4.8,234
```
````

### busiest_metro (5 rows, 3 columns; data/metro.csv)

````
Which five Paris Métro stations had the most passengers?

```csv
name,lines,passengers
Gare du Nord,"4, 5",34503097
Saint-Lazare,"3, 12, 13, 14",33128384
Gare de Lyon,"1, 14",28640475
Montparnasse—Bienvenüe,"4, 6, 12, 13",20407224
Gare de l'Est,"4, 5, 7",15538471
```
````

### four_constants (4 rows, 3 columns; data/constants.csv)

````
Give me the values of the speed of light, the Planck constant, the elementary charge and the Avogadro constant, with their units.

```csv
name,value,units
Avogadro constant,6.02214076e+23,mol^-1
elementary charge,1.602176634e-19,C
Planck constant,6.62607015e-34,J Hz^-1
speed of light in vacuum,299792458,m s^-1
```
````

### oxygen_isotopes (3 rows, 2 columns; data/nuclides.csv)

````
What are the stable isotopes of oxygen, and how much of natural oxygen is each?

```csv
isotope,abundance_pct
oxygen-16,99.757
oxygen-17,0.038
oxygen-18,0.204
```
````

### cannes_longest (3 rows, 3 columns; data/films.csv)

````
Which were the three longest films in competition at Cannes in 2019?

```csv
title,director,run_time
"Mektoub, My Love: Intermezzo",Abdellatif Kechiche,3h 32m
A Hidden Life,Terrence Malick,2h 54m
Once Upon a Time in... Hollywood,Quentin Tarantino,2h 41m
```
````

### engineer_levels (5 rows, 3 columns; data/tech_salaries.csv)

````
What's the total compensation at each engineering level, L3 to L7?

```csv
level,role,total_comp
L3,Software Engineer,205000
L4,Software Engineer,305000
L5,Senior Engineer,440000
L6,Staff Engineer,625000
L7,Principal Engineer,900000
```
````

### gibraltar_hottest (5 rows, 3 columns; data/gibraltar.csv)

````
When were the five hottest readings at Gibraltar's weather station in May 2023?

```csv
date,time,temp
2023-05-09,16:20,30
2023-05-09,16:50,30
2023-05-09,17:20,30
2023-05-09,18:50,28.9
2023-05-09,19:20,28.9
```
````

## medium with structure: groups, spanners or formatted numbers

### pay_breakdown (10 rows, 7 columns; data/tech_salaries.csv)

````
Break down the pay for each role and level: base salary, bonus and equity, and the total.

```csv
role,level,location,base_salary,bonus,equity,total_comp
Software Engineer,L3,San Francisco,145000,15000,45000,205000
Software Engineer,L4,San Francisco,185000,25000,95000,305000
Senior Engineer,L5,New York,235000,40000,165000,440000
Staff Engineer,L6,Seattle,285000,55000,285000,625000
Principal Engineer,L7,San Francisco,340000,75000,485000,900000
Data Scientist,L3,Austin,155000,18000,50000,223000
Data Scientist,L4,Boston,195000,28000,105000,328000
Product Manager,L4,San Francisco,175000,35000,85000,295000
Product Manager,L5,New York,225000,50000,175000,450000
Engineering Manager,L5,Seattle,245000,45000,155000,445000
```
````

### italian_cars (15 rows, 6 columns; data/gtcars.csv)

````
Show me the Italian cars in this list, by maker, with their year, power, torque and price.

```csv
mfr,model,year,hp,trq,msrp
Ferrari,California,2015,553,557,198973
Ferrari,458 Italia,2014,562,398,233509
Ferrari,488 GTB,2016,661,561,245400
Ferrari,458 Spider,2015,562,398,263553
Ferrari,458 Speciale,2015,597,398,291744
Ferrari,FF,2015,652,504,295000
Ferrari,GTC4Lusso,2017,680,514,298000
Ferrari,F12Berlinetta,2015,731,509,319995
Ferrari,LaFerrari,2015,949,664,1416362
Lamborghini,Gallardo,2014,550,398,191900
Lamborghini,Huracan,2015,610,413,237250
Lamborghini,Aventador,2015,700,507,397500
Maserati,Ghibli,2016,345,369,70600
Maserati,Quattroporte,2016,404,406,99900
Maserati,Granturismo,2016,454,384,132825
```
````

### ontario_growth (10 rows, 4 columns; data/towny.csv)

````
How have Ontario's ten largest municipalities grown between the 1996 and 2021 censuses?

```csv
name,population_1996,population_2021,change_pct
Toronto,2385421,2794356,17.1
Ottawa,721136,1017449,41.1
Mississauga,544382,717961,31.9
Brampton,268251,656480,144.7
Hamilton,467799,569353,21.7
London,325699,422324,29.7
Markham,173383,338503,95.2
Vaughan,132549,323103,143.8
Kitchener,178420,256885,44
Windsor,197694,229660,16.2
```
````

### top_pizzas_by_type (12 rows, 4 columns; data/pizzaplace.csv)

````
What were the three best-selling pizzas of each type in 2015, with the number sold and the revenue?

```csv
type,name,pizzas_sold,revenue
chicken,bbq_ckn,2432,42768
chicken,thai_ckn,2371,43434.25
chicken,cali_ckn,2370,41409.5
classic,classic_dlx,2453,38180.5
classic,hawaiian,2422,32273.25
classic,pepperoni,2418,30161.75
supreme,sicilian,1938,30940.5
supreme,spicy_ital,1924,34831.25
supreme,ital_supr,1884,33476.75
veggie,four_cheese,1902,32265.7
veggie,veggie_veg,1526,24374.75
veggie,mexicana,1484,26780.75
```
````

### g7_populations (7 rows, 4 columns; data/countrypops.csv)

````
How have the G7 countries' populations changed since 1960? Show 1960, 1990 and 2022.

```csv
country_name,population_1960,population_1990,population_2022
Canada,17909356,27691138,38929902
Germany,72814900,79433029,84079811
France,46649927,58044701,67935660
United Kingdom,52400000,57247586,66971411
Italy,50199700,56719240,58856847
Japan,93216000,123478000,125124989
United States,180671000,249623000,333287557
```
````

### sp500_2015_months (12 rows, 6 columns; data/sp500.csv)

````
How did the S&P 500 do each month in 2015? Give the open, high, low and close for each month, and the volume traded.

```csv
month,open,high,low,close,volume
2015-01,2058.9,2072.36,1988.12,1994.99,77300040000
2015-02,1996.67,2119.59,1980.9,2104.5,68775560000
2015-03,2105.23,2117.52,2039.69,2067.89,76675850000
2015-04,2067.63,2125.92,2048.38,2085.51,69440940000
2015-05,2087.38,2134.72,2067.93,2107.39,65187730000
2015-06,2108.64,2129.87,2056.32,2063.11,73213980000
2015-07,2067,2132.82,2044.02,2103.84,77920590000
2015-08,2104.49,2112.66,1867.01,1972.18,84626790000
2015-09,1970.09,2020.86,1871.91,1920.03,79989370000
2015-10,1919.65,2094.32,1893.7,2079.36,85844900000
2015-11,2080.76,2116.48,2019.39,2080.41,75913590000
2015-12,2082.93,2104.27,1993.26,2043.94,83649260000
```
````

### api_overview (6 rows, 7 columns; data/api_latency.csv)

````
Give me an overview of our API: each endpoint's average, p95 and p99 latency, its request count and its error rate.

```csv
endpoint,method,avg_ms,p95_ms,p99_ms,requests,error_rate_pct
/api/users,GET,45,89,145,125043,0.01
/api/posts,GET,32,67,112,89234,0.003
/api/auth/login,POST,156,320,578,45678,0.512
/api/search,GET,234,456,892,34521,0.258
/api/upload,POST,1243,2456,4321,8934,5.104
/api/analytics,GET,678,1234,2345,12456,0.185
```
````

### repo_comparison (6 rows, 7 columns; data/github_repos.csv)

````
Compare these open-source projects: stars and forks, open and closed issues, and merged pull requests.

```csv
repo,language,stars,forks,issues_open,issues_closed,prs_merged
great-tables,Python,1834,67,23,234,456
polars,Rust,23456,1234,345,5678,8934
pandas,Python,38934,15678,2345,23456,12345
duckdb,C++,15234,890,123,3456,5678
quarto-cli,TypeScript,8234,456,89,1234,2345
plotly.py,Python,13456,2345,234,4567,6789
```
````

### gibraltar_week (7 rows, 5 columns; data/gibraltar.csv)

````
Summarize the weather at Gibraltar for the first week of May 2023, day by day: the lowest and highest temperature, the average humidity and the strongest wind.

```csv
date,temp_min,temp_max,humidity_avg_pct,wind_speed_max
2023-05-01,17.2,22.2,76,7.2
2023-05-02,17.2,22.2,82,6.7
2023-05-03,18.9,22.2,74,9.4
2023-05-04,16.1,26.1,66,6.7
2023-05-05,17.2,25,73,6.7
2023-05-06,17.2,25,66,7.6
2023-05-07,18.9,26.1,66,8.9
```
````

### blood_counts (9 rows, 7 columns; data/illness.csv)

````
Show how the patient's blood counts and liver tests changed over the stay, on days 3, 6 and 9, next to the normal range for each.

```csv
test,units,day_3,day_6,day_9,norm_l,norm_u
WBC,x10^9 / L,5.26,10.49,19.03,4,10
Neutrophils,x10^9 / L,4.87,18.21,16.59,2,8
RBC,x10^12 / L,5.72,4.83,3.32,4,5.5
Hb,g / L,153,115,95,120,160
PLT,x10^9 / L,67,26.2,25.6,100,300
ALT,U/L,12835,4263.1,512.4,9,50
AST,U/L,23672,8691,782.5,15,40
TBIL,umol/L,117.2,158.1,163.2,0,18.8
DBIL,umol/L,71.4,143.9,126.3,0,6.8
```
````

### metro_connections (10 rows, 6 columns; data/metro.csv)

````
For the ten busiest Paris Métro stations, show their lines, their RER, tram and Transilien connections, and their passenger numbers.

```csv
name,lines,connect_rer,connect_tramway,connect_transilien,passengers
Gare du Nord,"4, 5","B, D, E",,"H, K",34503097
Saint-Lazare,"3, 12, 13, 14",E,,"J, L",33128384
Gare de Lyon,"1, 14","A, D",,R,28640475
Montparnasse—Bienvenüe,"4, 6, 12, 13",,,N,20407224
Gare de l'Est,"4, 5, 7",,,P,15538471
Bibliothèque François Mitterrand,14,C,T3a,,11104474
République,"3, 5, 8, 9, 11",,,,11079708
Les Halles,4,"A, B, D",,,10623876
La Défense,1,"A, E",T2,"L, U",9256802
Châtelet,"1, 4, 7, 11, 14","A, B, D",,,8350794
```
````

### carbonyl_photolysis (13 rows, 6 columns; data/photolysis.csv)

````
For each carbonyl compound, list its photolysis channels (the products) with the photolysis parameters l, m and n.

```csv
cmpd_name,cmpd_formula,products,l,m,n
formaldeyde,HCHO,-> HCO + H,4.642e-05,0.762,0.353
formaldeyde,HCHO,-> CO + H2,6.853e-05,0.477,0.323
acetaldehyde,CH3CHO,-> HCO + CH3,7.344e-06,1.202,0.417
propionaldehyde,C2H5CHO,-> HCO + C2H5,2.879e-05,1.067,0.358
n-butyraldehyde,n-C3H7CHO,-> HCO + n-C3H7,2.792e-05,0.805,0.338
n-butyraldehyde,n-C3H7CHO,-> CH3CHO + C2H4,1.675e-05,0.805,0.338
i-butyraldehyde,i-C3H7CHO,-> HCO + i-C3H7,7.914e-05,0.764,0.364
methacrolein,CH2=C(CH3)CHO,-> CH3C=CH2 + HCO,1.482e-06,0.396,0.298
methacrolein,CH2=C(CH3)CHO,-> CH2=C(CH3)CO + H,1.482e-06,0.396,0.298
acetone,CH3C(O)CH3,-> CH3CO + CH3,7.992e-07,1.578,0.271
methyl ethyl ketone,CH3C(O)C2H5,-> CH3CO + C2H5,5.804e-06,1.092,0.377
methyl vinyl ketone,CH3C(O)CH=CH2,-> CH3CH=CH2 + CO,2.425e-06,0.395,0.296
methyl vinyl ketone,CH3C(O)CH=CH2,-> CH3CO + CH=CH2,2.425e-06,0.395,0.296
```
````

### carbon_isotopes (14 rows, 5 columns; data/nuclides.csv)

````
List the isotopes of carbon with their half-lives and how each one decays.

```csv
isotope,half_life_s,decay_mode,decay_pct,abundance
carbon-8,3.50952088516451e-21,2P,1,
carbon-9,0.1265,EC+B+,1,
carbon-10,19.29,EC+B+,1,
carbon-11,1221.84,EC+B+,1,
carbon-12,,,,0.9894
carbon-13,,,,0.0106
carbon-14,179874478055.174,B-,1,
carbon-15,2.449,B-,1,
carbon-16,0.747,B-,1,
carbon-17,0.193,B-,1,
carbon-18,0.092,B-,1,
carbon-19,0.0463,B-,1,
carbon-20,0.0163,B-,1,
carbon-22,0.0061,B-,1,
```
````

### alkane_oh_rates (8 rows, 4 columns; data/reactions.csv)

````
Show the OH rate constants at 298 K for the straight-chain alkanes, methane to octane, with their formula and molecular weight.

```csv
cmpd_name,cmpd_formula,cmpd_mwt,OH_k298
methane,CH4,16.04,6.36e-15
ethane,C2H6,30.07,2.49e-13
propane,C3H8,44.1,1.11e-12
n-butane,C4H10,58.12,2.38e-12
n-pentane,C5H12,72.15,3.76e-12
n-hexane,C6H14,86.18,4.97e-12
n-heptane,C7H16,100.2,6.23e-12
n-octane,C8H18,114.23,8.48e-12
```
````

### checkout_full (4 rows, 7 columns; data/ab_test_results.csv)

````
Give me the full results of our checkout-page test: users, conversions and conversion rate, revenue, average session length and bounce rate for each version.

```csv
variant,users,conversions,conversion_rate,revenue,avg_session_sec,bounce_rate
Control,50000,2345,0.0469,234500,245,0.42
Test A,50000,2678,0.0536,294350,289,0.38
Test B,50000,2234,0.0447,256780,267,0.45
Test C,50000,2890,0.0578,321450,312,0.35
```
````

### coffee_shops (10 rows, 8 columns; data/coffee_ratings.csv)

````
Compare the drinks at these coffee shops: price, rating and votes, and each shop's scores for barista skill, ambiance and wifi speed.

```csv
shop,drink,price,rating,votes,barista_skill,ambiance,wifi_speed
Blue Bottle,Espresso,3.5,4.8,234,5,4,95
Blue Bottle,Latte,5.25,4.6,456,5,4,95
Four Barrel,Espresso,3.5,4.9,789,5,4,100
Philz,Mint Mojito,5.5,4.8,1234,4,3,45
Philz,Iced Coffee,4.25,4.5,890,3,3,45
Ritual,Cappuccino,4.75,4.9,345,5,5,110
Ritual,Cortado,4.25,4.7,234,5,5,110
Sightglass,Cold Brew,5,4.6,456,4,4,85
Stumptown,Pour Over,4.5,4.9,567,5,5,120
Stumptown,Espresso,3.75,4.7,189,4,5,120
```
````

## large: 20–50 rows

### all_gtcars (47 rows, 6 columns; data/gtcars.csv)

````
List every car in this data with its maker, year, body style, power and price.

```csv
mfr,model,year,bdy_style,hp,msrp
Acura,NSX,2017,coupe,573,156000
Aston Martin,DB11,2017,coupe,608,211195
Aston Martin,Rapide S,2016,sedan,552,205300
Aston Martin,Vanquish,2016,coupe,568,287250
Aston Martin,Vantage,2016,coupe,430,103300
Audi,R8,2015,coupe,430,115900
Audi,RS 7,2016,hatchback,560,108900
Audi,S6,2016,sedan,450,70900
Audi,S7,2016,hatchback,450,82900
Audi,S8,2016,sedan,520,114900
BMW,6-Series,2016,coupe,315,77300
BMW,M4,2016,coupe,425,65700
BMW,M5,2016,sedan,560,94100
BMW,M6,2016,coupe,560,113400
BMW,i8,2016,coupe,357,140700
Bentley,Continental GT,2016,coupe,500,198500
Chevrolet,Corvette,2016,coupe,650,88345
Dodge,Viper,2017,coupe,645,95895
Ferrari,458 Italia,2014,coupe,562,233509
Ferrari,458 Speciale,2015,coupe,597,291744
Ferrari,458 Spider,2015,convertible,562,263553
Ferrari,488 GTB,2016,coupe,661,245400
Ferrari,California,2015,convertible,553,198973
Ferrari,F12Berlinetta,2015,coupe,731,319995
Ferrari,FF,2015,coupe,652,295000
Ferrari,GTC4Lusso,2017,coupe,680,298000
Ferrari,LaFerrari,2015,coupe,949,1416362
Ford,GT,2017,coupe,647,447000
Jaguar,F-Type,2016,coupe,340,65000
Lamborghini,Aventador,2015,coupe,700,397500
Lamborghini,Gallardo,2014,coupe,550,191900
Lamborghini,Huracan,2015,coupe,610,237250
Lotus,Evora,2017,coupe,400,91900
Maserati,Ghibli,2016,sedan,345,70600
Maserati,Granturismo,2016,coupe,454,132825
Maserati,Quattroporte,2016,sedan,404,99900
McLaren,570,2016,coupe,570,184900
Mercedes-Benz,AMG GT,2016,coupe,503,129900
Mercedes-Benz,SL-Class,2016,convertible,329,85050
Nissan,GT-R,2016,coupe,545,101770
Porsche,718 Boxster,2017,convertible,300,56000
Porsche,718 Cayman,2017,coupe,300,53900
Porsche,911,2016,coupe,350,84300
Porsche,Panamera,2016,sedan,310,78100
Rolls-Royce,Dawn,2016,convertible,563,335000
Rolls-Royce,Wraith,2016,coupe,624,304350
Tesla,Model S,2017,sedan,259,74500
```
````

### ontario_top30 (30 rows, 6 columns; data/towny.csv)

````
Show Ontario's 30 largest municipalities in 2021, with their type, their 2016 and 2021 populations, the change and the density.

```csv
name,csd_type,population_2016,population_2021,pop_change_2016_2021_pct,density_2021
Toronto,city,2731571,2794356,2.3,4427.8
Ottawa,city,934243,1017449,8.9,364.9
Mississauga,city,721599,717961,-0.5,2452.6
Brampton,city,593638,656480,10.6,2469
Hamilton,city,536917,569353,6,509.1
London,city,383822,422324,10,1004.3
Markham,city,328966,338503,2.9,1604.8
Vaughan,city,306233,323103,5.5,1186
Kitchener,city,233222,256885,10.2,1877.7
Windsor,city,217188,229660,5.7,1572.8
Oakville,town,193832,213759,10.3,1538.5
Richmond Hill,city,195022,202022,3.6,2004.4
Burlington,city,183314,186948,2,1004.4
Oshawa,city,159458,175383,10,1203.6
Greater Sudbury,city,161531,166004,2.8,52.1
Barrie,city,141434,147829,4.5,1493.1
Guelph,city,131794,143740,9.1,1644.1
Whitby,town,128377,138501,7.9,944.2
Cambridge,city,129920,138479,6.6,1225.6
St. Catharines,city,133113,136803,2.8,1422.1
Milton,town,110128,132979,20.8,365.5
Kingston,city,123798,132485,7,293.4
Ajax,town,119677,126666,5.8,1900.8
Waterloo,city,104986,121436,15.7,1895.7
Thunder Bay,city,107909,108843,0.9,332.1
Brantford,city,98563,104688,6.2,1061.2
Chatham-Kent,municipality,101647,103988,2.3,42.4
Clarington,municipality,92013,101427,10.2,166
Pickering,city,91771,99186,8.1,429.2
Niagara Falls,city,88071,94415,7.2,449.1
```
````

### most_populous (25 rows, 3 columns; data/countrypops.csv)

````
Which were the 25 most populous countries in 2022, and how many people did each have in 2000?

```csv
country_name,population_2000,population_2022
India,1059633675,1417173173
China,1262645000,1412175000
United States,282162411,333287557
Indonesia,214072421,275501339
Pakistan,154369924,235824862
Nigeria,122851984,218541212
Brazil,175873720,215313498
Bangladesh,129193327,171186372
Russian Federation,146596869,143555736
Mexico,97873442,127504125
Japan,126843000,125124989
Ethiopia,67031867,123379924
Philippines,77958223,115559009
Egypt,71371371,110990103
Congo (Democratic Republic),48616317,99010212
Vietnam,79001142,98186856
Iran (Islamic Republic),65544383,88550570
Turkiye,64113547,85341241
Germany,82211508,84079811
Thailand,63066603,71697030
France,60921384,67935660
United Kingdom,58892514,66971411
Tanzania,34463704,65497748
South Africa,46813266,59893885
Italy,56942108,58856847
```
````

### all_pizzas (32 rows, 4 columns; data/pizzaplace.csv)

````
Show every pizza on the menu with its type, the number sold in 2015 and the revenue.

```csv
name,type,pizzas_sold,revenue
classic_dlx,classic,2453,38180.5
bbq_ckn,chicken,2432,42768
hawaiian,classic,2422,32273.25
pepperoni,classic,2418,30161.75
thai_ckn,chicken,2371,43434.25
cali_ckn,chicken,2370,41409.5
sicilian,supreme,1938,30940.5
spicy_ital,supreme,1924,34831.25
southw_ckn,chicken,1917,34705.75
big_meat,classic,1914,22968
four_cheese,veggie,1902,32265.7
ital_supr,supreme,1884,33476.75
veggie_veg,veggie,1526,24374.75
mexicana,veggie,1484,26780.75
napolitana,classic,1464,24087
prsc_argla,supreme,1457,24193.25
spinach_fet,veggie,1446,23271.25
peppr_salami,supreme,1446,25529
ital_cpcllo,classic,1438,25094
the_greek,classic,1420,28454.1
five_cheese,veggie,1409,26066.5
pep_msh_pep,classic,1359,18834.5
green_garden,veggie,997,13955.75
ckn_alfredo,chicken,987,16900.25
ital_veggie,veggie,981,16019.25
ckn_pesto,chicken,973,16701.75
spin_pesto,veggie,970,15596
soppressata,supreme,961,16425.75
spinach_supr,supreme,950,15277.75
calabrese,supreme,937,15934.25
mediterraneo,veggie,934,15360.5
brie_carre,supreme,490,11588.5
```
````

### sp500_late_2015 (30 rows, 6 columns; data/sp500.csv)

````
Show the S&P 500's daily open, high, low, close and volume for the last 30 trading days of 2015.

```csv
date,open,high,low,close,volume
2015-11-18,2051.99,2085.31,2051.99,2083.58,3926390000
2015-11-19,2083.7,2086.74,2078.76,2081.24,3628110000
2015-11-20,2082.82,2097.06,2082.82,2089.17,3929600000
2015-11-23,2089.41,2095.61,2081.39,2086.59,3587980000
2015-11-24,2084.42,2094.12,2070.29,2089.14,3884930000
2015-11-25,2089.3,2093,2086.3,2088.87,2852940000
2015-11-27,2088.82,2093.29,2084.13,2090.11,1466840000
2015-11-30,2090.95,2093.81,2080.41,2080.41,4245030000
2015-12-01,2082.93,2103.37,2082.93,2102.63,3712120000
2015-12-02,2101.71,2104.27,2077.11,2079.51,3950640000
2015-12-03,2080.71,2085,2042.35,2049.62,4306490000
2015-12-04,2051.24,2093.84,2051.24,2091.69,4214910000
2015-12-07,2090.42,2090.42,2066.78,2077.07,4043820000
2015-12-08,2073.39,2073.85,2052.32,2063.59,4173570000
2015-12-09,2061.17,2080.33,2036.53,2047.62,4385250000
2015-12-10,2047.93,2067.65,2045.67,2052.23,3715150000
2015-12-11,2047.27,2047.27,2008.8,2012.37,4301060000
2015-12-14,2013.37,2022.92,1993.26,2021.94,4612440000
2015-12-15,2025.55,2053.87,2025.55,2043.41,4353540000
2015-12-16,2046.5,2076.72,2042.43,2073.07,4635450000
2015-12-17,2073.76,2076.37,2041.66,2041.89,4327390000
2015-12-18,2040.81,2040.81,2005.33,2005.55,6683070000
2015-12-21,2010.27,2022.9,2005.93,2021.15,3760280000
2015-12-22,2023.15,2042.74,2020.49,2038.97,3520860000
2015-12-23,2042.2,2064.73,2042.2,2064.29,3484090000
2015-12-24,2063.52,2067.36,2058.73,2060.99,1411860000
2015-12-28,2057.77,2057.77,2044.2,2056.5,2492510000
2015-12-29,2060.54,2081.56,2060.54,2078.36,2542000000
2015-12-30,2077.34,2077.34,2061.97,2063.36,2367430000
2015-12-31,2060.59,2062.54,2043.62,2043.94,2655330000
```
````

### metro_top30 (30 rows, 3 columns; data/metro.csv)

````
List the 30 busiest Paris Métro stations with their lines and passenger numbers.

```csv
name,lines,passengers
Gare du Nord,"4, 5",34503097
Saint-Lazare,"3, 12, 13, 14",33128384
Gare de Lyon,"1, 14",28640475
Montparnasse—Bienvenüe,"4, 6, 12, 13",20407224
Gare de l'Est,"4, 5, 7",15538471
Bibliothèque François Mitterrand,14,11104474
République,"3, 5, 8, 9, 11",11079708
Les Halles,4,10623876
La Défense,1,9256802
Châtelet,"1, 4, 7, 11, 14",8350794
Bastille,"1, 5, 8",8069243
Belleville,"2, 11",7314438
Hôtel de Ville,"1, 11",7251729
Place d'Italie,"5, 6, 7",7119097
Bobigny—Pablo Picasso,5,6561327
Strasbourg—Saint-Denis,"4, 8, 9",6345770
Gare d'Austerlitz,"5, 10",6318543
Franklin D. Roosevelt,"1, 9",6173830
Mairie de Montreuil,9,6158487
Nation,"1, 2, 6, 9",6050797
Havre—Caumartin,"3, 9",5894982
Château Rouge,4,5841122
Aubervilliers—Pantin—Quatre Chemins,7,5616435
Porte de Clignancourt,4,5611814
Porte de Vincennes,1,5446602
Barbès—Rochechouart,"2, 4",5390939
Madeleine,"8, 12, 14",5330928
Trocadéro,"6, 9",5284134
Porte de Clichy,"13, 14",5278497
Villejuif—Louis Aragon,7,5218070
```
````

### proton_constants (48 rows, 4 columns; data/constants.csv)

````
List the physical constants that involve the proton, with their values, uncertainties and units.

```csv
name,value,uncert,units
alpha particle-proton mass ratio,3.97259969009,2.2e-10,
deuteron-proton mag. mom. ratio,0.30701220939,7.9e-10,
deuteron-proton mass ratio,1.99900750139,1.1e-10,
electron-proton mag. mom. ratio,-658.21068789,2e-07,
electron-proton mass ratio,0.000544617021487,3.3e-14,
electron to shielded proton mag. mom. ratio,-658.2275971,7.2e-06,
helion-proton mass ratio,2.99315267167,1.3e-10,
muon-proton mag. mom. ratio,-3.183345142,7.1e-08,
muon-proton mass ratio,0.1126095264,2.5e-09,
neutron-proton mag. mom. ratio,-0.68497934,1.6e-07,
neutron-proton mass difference,2.30557435e-30,8.2e-37,kg
neutron-proton mass difference energy equivalent,2.07214689e-13,7.4e-20,J
neutron-proton mass difference energy equivalent in MeV,1.29333236,4.6e-07,MeV
neutron-proton mass difference in u,0.00138844933,4.9e-10,u
neutron-proton mass ratio,1.00137841931,4.9e-10,
neutron to shielded proton mag. mom. ratio,-0.68499694,1.6e-07,
proton charge to mass quotient,95788331.56,0.029,C kg^-1
proton Compton wavelength,1.32140985539e-15,4e-25,m
proton-electron mass ratio,1836.15267343,1.1e-07,
proton g factor,5.5856946893,1.6e-09,
proton gyromag. ratio,267522187.44,0.11,s^-1 T^-1
proton gyromag. ratio in MHz/T,42.577478518,1.8e-08,MHz T^-1
proton mag. mom.,1.41060679736e-26,6e-36,J T^-1
proton mag. mom. to Bohr magneton ratio,0.0015210322023,4.6e-13,
proton mag. mom. to nuclear magneton ratio,2.79284734463,8.2e-10,
proton mag. shielding correction,2.5689e-05,1.1e-08,
proton mass,1.67262192369e-27,5.1e-37,kg
proton mass energy equivalent,1.50327761598e-10,4.6e-20,J
proton mass energy equivalent in MeV,938.27208816,2.9e-07,MeV
proton mass in u,1.007276466621,5.3e-11,u
proton molar mass,0.00100727646627,3.1e-13,kg mol^-1
proton-muon mass ratio,8.88024337,2e-07,
proton-neutron mag. mom. ratio,-1.45989805,3.4e-07,
proton-neutron mass ratio,0.99862347812,4.9e-10,
proton relative atomic mass,1.007276466621,5.3e-11,
proton rms charge radius,8.414e-16,1.9e-18,m
proton-tau mass ratio,0.528051,3.6e-05,
reduced proton Compton wavelength,2.10308910336e-16,6.4e-26,m
shielded helion to proton mag. mom. ratio,-0.7617665618,8.9e-09,
shielded helion to shielded proton mag. mom. ratio,-0.7617861313,3.3e-09,
shielded proton gyromag. ratio,267515315.1,2.9,s^-1 T^-1
shielded proton gyromag. ratio in MHz/T,42.57638474,4.6e-07,MHz T^-1
shielded proton mag. mom.,1.41057056e-26,1.5e-34,J T^-1
shielded proton mag. mom. to Bohr magneton ratio,0.001520993128,1.7e-11,
shielded proton mag. mom. to nuclear magneton ratio,2.792775599,3e-08,
tau-proton mass ratio,1.89376,0.00013,
triton-proton mass ratio,2.99371703414,1.5e-10,
triton to proton mag. mom. ratio,1.0666399191,2.1e-09,
```
````

### all_lab_results (39 rows, 8 columns; data/illness.csv)

````
Show all of the patient's lab results on days 3, 5, 7 and 9, with the units and the normal range for each test.

```csv
test,units,day_3,day_5,day_7,day_9,norm_l,norm_u
Viral load,copies per mL,12000,1600,760,250,,
WBC,x10^9 / L,5.26,9.92,24.77,19.03,4,10
Neutrophils,x10^9 / L,4.87,7.92,22.08,16.59,2,8
RBC,x10^12 / L,5.72,4.23,4.12,3.32,4,5.5
Hb,g / L,153,126,75,95,120,160
PLT,x10^9 / L,67,27.4,74.1,25.6,100,300
ALT,U/L,12835,6426.7,1623.7,512.4,9,50
AST,U/L,23672,14730,2189,782.5,15,40
TBIL,umol/L,117.2,137.2,127.3,163.2,0,18.8
DBIL,umol/L,71.4,94.6,117.8,126.3,0,6.8
NH3,mmol/L,115.2,131,84.2,91.9,10,47
PT,s,24.6,53.7,22.6,29.5,9.4,12.5
APTT,s,39.2,65.9,62.4,114.7,25.1,36.5
PTA,%,41,19,51,31,70,130
DD,mg / L,32.9,24.5,18.7,64.8,0,5
FDP,ug / mL,84.7,77.2,,291.7,0,5
Fibrinogen,mg / dL,238.1,135,105.7,64.3,200,400
LDH,U/L,5727.3,2418.7,,,80,285
HBDH,,5971.2,4826.9,,,74,182
CK,U/L,725,760.2,,,38,174
CKMB,U/L,75,58,,,,25
BNP,pg / mL,37,73,482,1332,,100
MYO,ng / mL,636.6,364.6,9999,9999,0,140
TnI,ng / mL,0.026,0.046,0.141,8.937,0,0.028
CREA,umol / L,705.6,523.6,259.6,211.4,59,104
BUN,mmol / L,20.13,13.33,4.23,3.41,1.7,8.3
AMY,U / L,,394.6,,538.9,0,115
LPS,U / L,,526.9,,414.5,5.6,51.3
K,mmol / L,4.19,4.34,4.53,5.74,3.5,5.3
Na,mmol / L,136.3,142.1,144.8,144.2,137,147
Cl,mmol / L,91.2,96.6,102.1,105.2,99,110
Ca,mmol / L,1.74,2.25,2.16,2.29,2.2,2.55
P,mmol / L,2.96,1.47,0.97,1.63,0.81,1.45
Lac,mmol / L,2.32,2.19,,5.46,1.33,1.78
CRP,mg / L,43.6,28.6,,6.4,0,5
PCT,ng / mL,0.57,1.35,1.79,5.92,,0.05
IL-6,,,165.9,74.6,,,7
CD3+CD4+,T cells per uL,,153,243,252,706,1125
CD3+CD8+,T cells per uL,,135,132,410,323,836
```
````

### gibraltar_day (45 rows, 8 columns; data/gibraltar.csv)

````
Show me every weather reading at Gibraltar on 15 May 2023.

```csv
time,temp,dew_point,humidity,wind_dir,wind_speed,pressure,condition
00:20,21.1,11.1,0.53,WSW,5.4,1018.3,Fair
00:50,20,12.2,0.6,W,6.3,1018.3,Fair
01:20,20,12.2,0.6,W,5.8,1018.3,Fair
01:50,20,12.8,0.64,W,4.5,1018.3,Fair
02:20,20,12.2,0.6,SW,4.5,1017.3,Fair
02:50,20,11.1,0.56,WSW,4.5,1017.3,Fair
03:20,20,11.1,0.56,W,4.5,1017.3,Fair
03:50,18.9,12.8,0.68,W,5.4,1016.3,Fair
04:20,20,12.8,0.64,W,5.8,1016.3,Fair
04:50,18.9,12.2,0.64,W,5.8,1016.3,Fair
05:20,18.9,12.2,0.64,SW,5.4,1016.3,Fair
05:50,18.9,12.8,0.68,WSW,4,1016.3,Fair
06:50,18.9,12.2,0.64,SW,4.5,1016.3,Fair
07:50,18.9,12.2,0.64,SW,4,1016.3,Fair
08:50,20,12.2,0.6,WSW,4.5,1016.3,Fair
09:20,20,12.8,0.64,WSW,4,1016.3,Fair
09:50,20,12.2,0.6,WSW,3.6,1016.3,Fair
10:20,21.1,12.8,0.6,WSW,3.6,1016.3,Fair
10:50,22.2,13.9,0.6,SSW,5.4,1016.3,Fair
11:20,22.2,13.9,0.6,SSW,4.5,1016.3,Fair
11:50,22.8,15,0.61,SSW,4.5,1016.3,Fair
12:20,23.9,13.9,0.53,SSW,4,1016.3,Fair
12:50,23.9,13.9,0.53,S,5.4,1016.3,Fair
13:20,25,13.9,0.5,SSW,4,1015.2,Fair
13:50,26.1,12.8,0.44,W,6.7,1015.2,Fair
14:20,27.2,12.2,0.39,WSW,5.8,1015.2,Fair
14:50,27.2,11.1,0.37,W,7.2,1015.2,Fair
15:20,27.2,12.2,0.39,W,6.7,1015.2,Fair
15:50,27.2,12.2,0.39,WSW,6.7,1014.6,Fair
16:20,23.9,12.8,0.5,SSW,6.7,1014.6,Fair
16:50,26.1,12.8,0.44,SSW,5.4,1014.6,Fair
17:20,25,15,0.54,SSW,6.7,1014.6,Fair
17:50,25,13.9,0.5,SSW,6.3,1014.6,Fair
18:20,25,12.2,0.44,SW,5.4,1014.6,Fair
18:50,25,12.8,0.47,WSW,4.5,1014.6,Fair
19:20,26.1,12.2,0.42,SW,4,1014.6,Fair
19:50,23.9,12.2,0.47,W,6.7,1014.6,Fair
20:20,23.9,11.1,0.44,W,6.3,1014.6,Fair
20:50,23.9,10,0.41,WSW,5.4,1014.6,Fair
21:20,22.8,8.9,0.41,WSW,4.5,1014.6,Fair
21:50,22.2,11.1,0.5,W,5.4,1014.6,Fair
22:20,22.2,11.1,0.5,W,6.7,1014.6,Fair
22:50,22.2,11.1,0.5,W,6.7,1014.6,Fair
23:20,22.2,10,0.46,W,5.8,1015.2,Fair
23:50,22.2,8.9,0.43,W,5.8,1014.6,Fair
```
````

### solar_zenith_morning (32 rows, 6 columns; data/sza.csv)

````
Show the solar zenith angle through the morning at 40°N and 50°N, in January, April, July and October.

```csv
latitude,true_solar_time,jan,apr,jul,oct
40,05:00,,,86,
40,05:30,,,80.8,
40,06:00,,87.1,75.4,
40,06:30,,81.4,69.9,86.3
40,07:00,,75.6,64.3,80.6
40,07:30,89,70,58.6,75.1
40,08:00,84.2,64.4,52.8,69.7
40,08:30,79.8,59,47.1,64.5
40,09:00,75.7,53.8,41.4,59.6
40,09:30,72.1,49,35.8,55.1
40,10:00,69,44.6,30.4,51.2
40,10:30,66.4,40.9,25.4,47.8
40,11:00,64.6,38,21.1,45.3
40,11:30,63.4,36.2,18,43.6
40,12:00,63,35.5,16.9,43.1
50,04:00,,,89.7,
50,04:30,,,85.7,
50,05:00,,,81.5,
50,05:30,,,77.1,
50,06:00,,86.6,72.5,
50,06:30,,81.8,67.8,87.6
50,07:00,,76.9,63,82.8
50,07:30,,72.2,58.2,78.2
50,08:00,,67.6,53.4,73.8
50,08:30,86.5,63.2,48.7,69.6
50,09:00,83.2,59.1,44.1,65.7
50,09:30,80.2,55.4,39.7,62.1
50,10:00,77.7,52,35.6,59.1
50,10:30,75.7,49.3,32.1,56.5
50,11:00,74.2,47.2,29.3,54.7
50,11:30,73.3,45.9,27.5,53.5
50,12:00,73,45.5,26.9,53.1
```
````

### cannes_2019 (21 rows, 4 columns; data/films.csv)

````
List the films in competition at Cannes in 2019, with the director, the countries and the running time.

```csv
title,director,countries_of_origin,run_time
A Hidden Life,Terrence Malick,"GB,DE,US",2h 54m
Atlantics,Mati Diop,"FR,SN,BE",1h 46m
Bacurau,"Juliano Dornelles, Kleber Mendonça Filho","BR,FR",2h 11m
Pain and Glory,Pedro Almodóvar,"ES,FR",1h 53m
Frankie,Ira Sachs,"FR,PT",1h 40m
Parasite,Bong Joon Ho,KR,2h 12m
The Traitor,Marco Bellocchio,"IT,FR,DE,BR",2h 33m
It Must Be Heaven,Elia Suleiman,"FR,QA,DE,CA,TR,PS",1h 42m
The Whistlers,Corneliu Porumboiu,"RO,FR,DE,CH,SE",1h 37m
Young Ahmed,"Jean-Pierre Dardenne, Luc Dardenne","BE,FR",1h 25m
Les Misérables,Ladj Ly,FR,1h 44m
Little Joe,Jessica Hausner,"AT,GB,DE,FR",1h 45m
Matthias & Maxime,Xavier Dolan,CA,1h 59m
"Mektoub, My Love: Intermezzo",Abdellatif Kechiche,FR,3h 32m
The Wild Goose Lake,Yi'nan Diao,"CN,FR",1h 53m
Once Upon a Time in... Hollywood,Quentin Tarantino,"US,GB,CN",2h 41m
Portrait of a Lady on Fire,Céline Sciamma,FR,2h 2m
Oh Mercy!,Arnaud Desplechin,FR,1h 59m
Sibyl,Justine Triet,"FR,BE",1h 41m
Sorry We Missed You,Ken Loach,"GB,FR,BE",1h 41m
The Dead Don't Die,Jim Jarmusch,US,1h 44m
```
````

### tallest_people (24 rows, 4 columns; data/peeps.csv)

````
Who in our contact list is 178 cm or taller? Give their country, height and weight, tallest first.

```csv
name,country,height_cm,weight_kg
Sezer Limburg,BEL,192,86.2
Neil Millar,CAN,189,78.9
Ryley Robertson,GBR,189,103.5
Iwan Olszewski,POL,188,96.5
Martin Bartůněk,USA,187,102.4
Nick Lettiere,CAN,187,83.6
Olger Bui,DEU,185,93.8
Scott Kaczmarek,AUS,185,88.4
Marcel Busch,GBR,184,86.4
Gilles Lafontaine,BEL,184,96.2
Brodie Wainewright,NZL,183,93.2
Gaweł Zając,POL,183,95.3
Oliver Mikkelsen,DNK,182,87.9
Umbert Simunič,SVN,182,100.2
Orville Boisvert,CAN,181,95.8
Ning Han,USA,181,99.7
Vejsil Crevar,SVN,180,93.2
Søren Lauridsen,DNK,180,77.8
Scott McKenzie,NZL,180,85
Thomas Engel,DEU,179,96.2
Lucas Fitzhardinge,AUS,179,89
Krzysztof Kowalczyk,POL,178,95.8
Hjalte Nielsen,DNK,178,93.6
Searlas Rossignol,BEL,178,93.8
```
````

### light_stable_nuclides (20 rows, 4 columns; data/nuclides.csv)

````
List the stable nuclides of the first ten elements with their natural abundance and atomic mass.

```csv
element,isotope,abundance,atomic_mass_u
hydrogen,H-1,0.999855,1.007825032
hydrogen,H-2,0.000145,2.014101778
helium,He-3,2e-06,3.016029322
helium,He-4,0.999998,4.002603254
lithium,Li-6,0.0485,6.015122887
lithium,Li-7,0.9515,7.016003434
beryllium,Be-9,1,9.012183062
boron,B-10,0.1965,10.012936862
boron,B-11,0.8035,11.009305166
carbon,C-12,0.9894,12
carbon,C-13,0.0106,13.003354835
nitrogen,N-14,0.996205,14.003074004
nitrogen,N-15,0.003795,15.000108898
oxygen,O-16,0.99757,15.994914619
oxygen,O-17,0.0003835,16.999131756
oxygen,O-18,0.002045,17.999159612
fluorine,F-19,1,18.998403162
neon,Ne-20,0.9048,19.992440175
neon,Ne-21,0.0027,20.993846685
neon,Ne-22,0.0925,21.991385113
```
````

### fastest_oh (30 rows, 4 columns; data/reactions.csv)

````
Which 30 compounds react fastest with OH at 298 K? Give the formula, the compound type and the rate constant.

```csv
cmpd_name,cmpd_formula,cmpd_type,OH_k298
trimethyl phosphite,C3H9O3P,unclassified,7.1e-10
1-naphthol,C10H8O,phenol,5.75e-10
alpha-terpinene,C10H16,cyclic di-/polyalkene,3.5e-10
alpha-phellandrene,C10H16,cyclic di-/polyalkene,3.2e-10
(1E)-1-methoxy-2-methylpent-1-en-3-one,C7H12O2,unsaturated non-aromatic oxygenate,3.03e-10
chlordimeform,C10H13N2Cl,unclassified,3e-10
alpha-humulene,C15H24,cyclic di-/polyalkene,2.9e-10
azulene,C10H8,polycyclic aromatic hydrocarbon,2.73e-10
"3,4-dihydroxy-3-hexene-2,5-dione",C6H8O4,unsaturated non-aromatic oxygenate,2.7e-10
"(3E)-4-methyl-3,5-hexadienal",C7H10O,unsaturated aldehyde,2.52e-10
"3(e)4-methylhex-3,5-dienal",C8H12O,unsaturated aldehyde,2.52e-10
beta-ocimene,C10H16,acyclic di-/polyalkene,2.52e-10
piperazine,C4H10N2,alkyl amine,2.38e-10
geraniol,C10H18O,unsaturated alcohol,2.3e-10
beta-farnesene,C15H24,acyclic di-/polyalkene,2.3e-10
dimethyl disulfide,C2H6S2,sulfide,2.3e-10
terpinolene,C10H16,cyclic di-/polyalkene,2.2e-10
alpha-farnesene,C15H24,acyclic di-/polyalkene,2.2e-10
"5-methyl-2,3-dihydrofuran",C5H8O,unsaturated ether,2.18e-10
myrcene,C10H16,acyclic di-/polyalkene,2.15e-10
toluene oxide,C7H8O,unsaturated ether,2.1e-10
"2,5-dimethyl-2,4-hexadiene",C8H14,acyclic conjugated dialkene,2.1e-10
"ethyl N,N,N′,N′-tetramethylphosphorodiamidate",C6H17N2O2P,unclassified,2.07e-10
"O,O-diethyl methylphosphonothioate",C5H13O2PS,unclassified,2.04e-10
3-methylpyrocatechol,C7H8O2,phenol,2e-10
beta-caryophyllene,C15H24,cyclic di-/polyalkene,2e-10
1-chloro-3-buten-2-one,C4H5OCl,unsaturated halogen-containing oxygenate (multiple halogens),1.9e-10
alpha-terpineol,C10H18O,unsaturated alcohol,1.9e-10
linalool,C10H18O,unsaturated alcohol,1.79e-10
2-naphthol,C10H8O,phenol,1.77e-10
```
````

### all_photolysis (34 rows, 7 columns; data/photolysis.csv)

````
List every photolysis reaction in this data: the compound, its formula and type, the products and the parameters l, m and n.

```csv
cmpd_name,cmpd_formula,type,products,l,m,n
ozone,O3,inorganic reactions,-> O(^1D) + O2,6.073e-05,1.743,0.474
ozone,O3,inorganic reactions,-> O(^3P) + O2,0.0004775,0.298,0.08
hydrogen peroxide,H2O2,inorganic reactions,-> OH + OH,1.041e-05,0.723,0.279
nitrogen dioxide,NO2,inorganic reactions,-> NO + O(^3P),0.01165,0.244,0.267
nitrate radical,NO3,inorganic reactions,-> NO + O2,0.02485,0.168,0.108
nitrate radical,NO3,inorganic reactions,-> NO2 + O(^3P),0.1747,0.155,0.125
nitrous acid,HONO,inorganic reactions,-> OH + NO,0.002644,0.261,0.288
nitric acid,HNO3,inorganic reactions,-> OH + NO2,9.312e-07,1.23,0.307
formaldeyde,HCHO,carbonyls,-> HCO + H,4.642e-05,0.762,0.353
formaldeyde,HCHO,carbonyls,-> CO + H2,6.853e-05,0.477,0.323
acetaldehyde,CH3CHO,carbonyls,-> HCO + CH3,7.344e-06,1.202,0.417
propionaldehyde,C2H5CHO,carbonyls,-> HCO + C2H5,2.879e-05,1.067,0.358
n-butyraldehyde,n-C3H7CHO,carbonyls,-> HCO + n-C3H7,2.792e-05,0.805,0.338
n-butyraldehyde,n-C3H7CHO,carbonyls,-> CH3CHO + C2H4,1.675e-05,0.805,0.338
i-butyraldehyde,i-C3H7CHO,carbonyls,-> HCO + i-C3H7,7.914e-05,0.764,0.364
methacrolein,CH2=C(CH3)CHO,carbonyls,-> CH3C=CH2 + HCO,1.482e-06,0.396,0.298
methacrolein,CH2=C(CH3)CHO,carbonyls,-> CH2=C(CH3)CO + H,1.482e-06,0.396,0.298
acetone,CH3C(O)CH3,carbonyls,-> CH3CO + CH3,7.992e-07,1.578,0.271
methyl ethyl ketone,CH3C(O)C2H5,carbonyls,-> CH3CO + C2H5,5.804e-06,1.092,0.377
methyl vinyl ketone,CH3C(O)CH=CH2,carbonyls,-> CH3CH=CH2 + CO,2.425e-06,0.395,0.296
methyl vinyl ketone,CH3C(O)CH=CH2,carbonyls,-> CH3CO + CH=CH2,2.425e-06,0.395,0.296
glyoxal,(CHO)2,:alpha:-dicarbonyls,-> CO + CO + H2,6.845e-05,0.13,0.201
glyoxal,(CHO)2,:alpha:-dicarbonyls,-> CO + HCHO,1.032e-05,0.13,0.201
glyoxal,(CHO)2,:alpha:-dicarbonyls,-> HCO + HCO,3.802e-05,0.644,0.312
methylglyoxal,CH3C(O)CHO,:alpha:-dicarbonyls,-> CH3CO + HCO,0.0001537,0.17,0.208
biacetyl,CH3C(O)C(O)CH3,:alpha:-dicarbonyls,-> CH3CO + CH3CO,0.0003326,0.148,0.215
methyl peroxide,CH3OOH,hydroperoxides,-> CH3O + OH,7.649e-06,0.682,0.279
methyl nitrate,CH3ONO2,organic nitrates,-> CH3O + NO2,1.588e-06,1.154,0.318
ethyl nitrate,C2H5ONO2,organic nitrates,-> C2H5O + NO2,1.907e-06,1.244,0.335
1-propyl nitrate,n-C3H7ONO2,organic nitrates,-> n-C3H7O + NO2,2.485e-06,1.196,0.328
isopropyl nitrate,i-C3H7ONO2,organic nitrates,-> i-C3H7O + NO2,4.095e-06,1.111,0.316
tert-butyl nitrate,t-C4H9ONO2,organic nitrates,-> t-C4H9O  + NO2,1.135e-05,0.974,0.309
propanone nitrate,CH3C(O)CH2ONO2,organic nitrates,-> CH3C(O)CH2O + NO2,7.549e-06,1.015,0.324
propanone nitrate,CH3C(O)CH2ONO2,organic nitrates,-> CH3CO + HCHO + NO2,4.365e-05,1.089,0.323
```
````

### canada_population (33 rows, 3 columns; data/countrypops.csv)

````
Show Canada's population each year from 1990 to 2022, with the change from the year before.

```csv
year,population,change
1990,27691138,414357
1991,28037420,346282
1992,28371264,333844
1993,28684764,313500
1994,29000663,315899
1995,29302311,301648
1996,29610218,307907
1997,29905948,295730
1998,30155173,249225
1999,30401286,246113
2000,30685730,284444
2001,31020902,335172
2002,31360079,339177
2003,31644028,283949
2004,31940655,296627
2005,32243753,303098
2006,32571174,327421
2007,32889025,317851
2008,33247118,358093
2009,33628895,381777
2010,34004889,375994
2011,34339328,334439
2012,34714222,374894
2013,35082954,368732
2014,35437435,354481
2015,35702908,265473
2016,36109487,406579
2017,36545236,435749
2018,37065084,519848
2019,37601230,536146
2020,38007166,405936
2021,38226498,219332
2022,38929902,703404
```
````
