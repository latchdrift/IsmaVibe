"""Well-known artists of every style, with their country: what a radio starts from
right away, while Wikidata and MusicBrainz bring the rest (and when they're down).
Names as the music services write them; ones shared with other artists are avoided.
"""
from __future__ import annotations

_RAW = {
    # ---- metal
    "symphonic deathcore": "Lorna Shore US|Shadow of Intent US|Mental Cruelty DE|Ov Sulfur US|Worm Shepherd US|Synestia FI|Immortal Disfigurement US|A Wake in Providence US",
    "blackened deathcore": "Lorna Shore US|Mental Cruelty DE|Carnifex US|Winds of Plague US|Worm Shepherd US|Ov Sulfur US|Make Them Suffer AU|Drown in Sulphur IT",
    "deathcore": "Whitechapel US|Thy Art Is Murder AU|Suicide Silence US|Chelsea Grin US|Slaughter to Prevail RU|Fit for an Autopsy US|Carnifex US|Despised Icon CA|Signs of the Swarm US|Infant Annihilator GB",
    "melodic death metal": "In Flames SE|Dark Tranquillity SE|At the Gates SE|Arch Enemy SE|Children of Bodom FI|Amon Amarth SE|Insomnium FI|Omnium Gatherum FI|The Black Dahlia Murder US|Soilwork SE|Kalmah FI|Be'lakor AU",
    "technical death metal": "Necrophagist DE|Archspire CA|Obscura DE|Suffocation US|Nile US|Cryptopsy CA|Cattle Decapitation US|Beyond Creation CA|Gorguts CA|Dying Fetus US|Decrepit Birth US|Spawn of Possession SE",
    "death metal": "Cannibal Corpse US|Morbid Angel US|Obituary US|Deicide US|Bolt Thrower GB|Entombed SE|Dismember SE|Vader PL|Bloodbath SE|Behemoth PL|Krisiun BR|Masacre CO|Crypta BR|Brujeria MX|Gatecreeper US",
    "symphonic black metal": "Dimmu Borgir NO|Cradle of Filth GB|Emperor NO|Carach Angren NL|Arcturus NO|Limbonic Art NO|Anorexia Nervosa FR|Bal-Sagoth GB|Septicflesh GR|Old Man's Child NO",
    "black metal": "Mayhem NO|Darkthrone NO|Immortal NO|Gorgoroth NO|Satyricon NO|Emperor NO|Marduk SE|Dark Funeral SE|Watain SE|Bathory SE|Rotting Christ GR|Venom GB|Behemoth PL|Mgła PL|Batushka PL|Wolves in the Throne Room US|Deafheaven US|Taake NO|Sargeist FI|Alcest FR|Inquisition CO",
    "grindcore": "Napalm Death GB|Terrorizer US|Pig Destroyer US|Nasum SE|Rotten Sound FI|Wormrot SG|Carcass GB|Full of Hell US|Insect Warfare US|Brutal Truth US",
    "extreme metal": "Behemoth PL|Cannibal Corpse US|Mayhem NO|Gojira FR|Strapping Young Lad CA|Anaal Nathrakh GB|Dimmu Borgir NO|Napalm Death GB|Vader PL|Meshuggah SE",
    "metalcore": "Killswitch Engage US|Parkway Drive AU|August Burns Red US|As I Lay Dying US|Bring Me The Horizon GB|Architects GB|While She Sleeps GB|All That Remains US|Trivium US|Bullet for My Valentine GB|Spiritbox CA|Electric Callboy DE|Jinjer UA|Converge US|Crystal Lake JP|Bad Omens US",
    "mathcore": "The Dillinger Escape Plan US|Converge US|Botch US|Coalesce US|Every Time I Die US|Norma Jean US|The Number Twelve Looks Like You US|Car Bomb US|SikTh GB|Rolo Tomassi GB",
    "djent": "Periphery US|TesseracT GB|Animals as Leaders US|Meshuggah SE|Monuments GB|Veil of Maya US|Northlane AU|Vildhjarta SE|After the Burial US|Born of Osiris US",
    "thrash metal": "Metallica US|Slayer US|Megadeth US|Anthrax US|Kreator DE|Sodom DE|Destruction DE|Testament US|Exodus US|Overkill US|Sepultura BR|Nervosa BR|Municipal Waste US|Havok US|Angelus Apatrida ES|Arkangel VE",
    "groove metal": "Pantera US|Lamb of God US|Machine Head US|Sepultura BR|Soulfly US|DevilDriver US|Gojira FR|Five Finger Death Punch US|Exhorder US|Bloodywood IN",
    "nu metal": "Korn US|Slipknot US|Limp Bizkit US|Linkin Park US|Deftones US|Papa Roach US|Mudvayne US|Static-X US|Coal Chamber US|P.O.D. US|Bloodywood IN|Tetrarch US|Crazy Town US",
    "alternative metal": "System of a Down US|Faith No More US|Deftones US|Breaking Benjamin US|Disturbed US|Chevelle US|Sevendust US|Godsmack US|Mudvayne US|Helmet US|Skindred GB|Puya PR",
    "industrial metal": "Rammstein DE|Ministry US|Fear Factory US|Rob Zombie US|Marilyn Manson US|Godflesh GB|Oomph! DE|Eisbrecher DE|Megaherz DE|KMFDM DE|Pain SE|Deathstars SE",
    "symphonic metal": "Nightwish FI|Within Temptation NL|Epica NL|Delain NL|After Forever NL|Xandria DE|Visions of Atlantis AT|Therion SE|Sirenia NO|Amaranthe SE|Leaves' Eyes DE|Beyond the Black DE",
    "gothic metal": "Type O Negative US|Paradise Lost GB|Lacuna Coil IT|Tristania NO|Theatre of Tragedy NO|Moonspell PT|Tiamat SE|Sentenced FI|Lacrimosa CH|Draconian SE|HIM FI",
    "folk metal": "Finntroll FI|Korpiklaani FI|Ensiferum FI|Eluveitie CH|Bloodywood IN|Mägo de Oz ES|Saurom ES|Arkona RU|Equilibrium DE|Týr FO|Turisas FI|Moonsorrow FI|Skyclad GB|In Extremo DE|Subway to Sally DE|The Hu MN|Alestorm GB|Wind Rose IT|Cruachan IE|Heidevolk NL|Skálmöld IS|Dalriada HU|Orphaned Land IL|Myrath TN|Trollfest NO|Metsatöll EE|Skyforger LV",
    "power metal": "Helloween DE|Blind Guardian DE|Stratovarius FI|Sonata Arctica FI|Gamma Ray DE|Rhapsody of Fire IT|DragonForce GB|Sabaton SE|Powerwolf DE|HammerFall SE|Angra BR|Kamelot US|Avantasia DE|Avalanch ES|Rata Blanca AR",
    "heavy metal": "Iron Maiden GB|Judas Priest GB|Black Sabbath GB|Ozzy Osbourne GB|Dio US|Motörhead GB|Accept DE|Saxon GB|Manowar US|Mercyful Fate DK|King Diamond DK|Barón Rojo ES|Rata Blanca AR|V8 AR|Kraken CO|Loudness JP|Metallica US|Ghost SE",
    "glam metal": "Mötley Crüe US|Poison US|Cinderella US|Ratt US|Skid Row US|Twisted Sister US|Quiet Riot US|Warrant US|Dokken US|W.A.S.P. US|Steel Panther US|Hanoi Rocks FI",
    "doom metal": "Candlemass SE|Electric Wizard GB|Saint Vitus US|My Dying Bride GB|Cathedral GB|Pallbearer US|Sleep US|Swallow the Sun FI|Crowbar US|Draconian SE|Reverend Bizarre FI|Windhand US",
    "progressive metal": "Dream Theater US|Opeth SE|Symphony X US|Queensrÿche US|Fates Warning US|Mastodon US|Haken GB|Leprous NO|Pain of Salvation SE|Between the Buried and Me US|Gojira FR|Caligula's Horse AU|Ayreon NL",
    "metal": "Metallica US|Iron Maiden GB|Black Sabbath GB|Slayer US|Pantera US|Judas Priest GB|Megadeth US|Rammstein DE|Sepultura BR|Slipknot US|Gojira FR|Amon Amarth SE|Nightwish FI|Cannibal Corpse US|Arch Enemy SE|Mastodon US|Kreator DE|Masacre CO|Bloodywood IN|Rata Blanca AR",
    # ---- punk
    "post-hardcore": "At the Drive-In US|Fugazi US|Thursday US|Underoath US|Alexisonfire CA|Pierce the Veil US|Sleeping With Sirens US|Silverstein CA|Glassjaw US|Thrice US|Saosin US|Coldrain JP",
    "hardcore punk": "Black Flag US|Minor Threat US|Bad Brains US|Dead Kennedys US|Agnostic Front US|Sick of It All US|Madball US|Turnstile US|Discharge GB|Ratos de Porão BR|Terror US|Cro-Mags US",
    "crust punk": "Amebix GB|Discharge GB|Nausea US|Wolfbrigade SE|Tragedy US|Disfear SE|Extreme Noise Terror GB|Anti Cimex SE|Martyrdöd SE",
    "pop punk": "blink-182 US|Green Day US|Sum 41 CA|New Found Glory US|Simple Plan CA|Good Charlotte US|All Time Low US|The Story So Far US|Paramore US|Neck Deep GB|A Day to Remember US|Avril Lavigne CA|State Champs US",
    "skate punk": "NOFX US|Pennywise US|Lagwagon US|No Use for a Name US|Millencolin SE|Bad Religion US|Strung Out US|Face to Face US|The Offspring US|Satanic Surfers SE|Propagandhi CA",
    "emo": "My Chemical Romance US|Jimmy Eat World US|Taking Back Sunday US|Dashboard Confessional US|American Football US|Sunny Day Real Estate US|Brand New US|The Used US|Hawthorne Heights US|Mineral US|Fall Out Boy US",
    "ska punk": "Rancid US|Reel Big Fish US|Less Than Jake US|The Mighty Mighty Bosstones US|Operation Ivy US|Streetlight Manifesto US|Ska-P ES|Goldfinger US|Catch 22 US|Voodoo Glow Skulls US",
    "street punk": "The Exploited GB|Cock Sparrer GB|Sham 69 GB|The Casualties US|G.B.H. GB|Anti-Flag US|Dropkick Murphys US|The Business GB|Cockney Rejects GB|Perkele SE",
    "punk": "Ramones US|Sex Pistols GB|The Clash GB|Misfits US|Dead Kennedys US|Bad Religion US|Rancid US|The Damned GB|La Polla Records ES|Los Violadores AR|2 Minutos AR|Attaque 77 AR|La Pestilencia CO|I.R.A. CO|Die Toten Hosen DE",
    # ---- rock
    "post-grunge": "Foo Fighters US|Creed US|Nickelback CA|3 Doors Down US|Bush GB|Live US|Seether ZA|Puddle of Mudd US|Shinedown US|Staind US|Collective Soul US",
    "grunge": "Nirvana US|Pearl Jam US|Soundgarden US|Alice in Chains US|Stone Temple Pilots US|Mudhoney US|Screaming Trees US|Temple of the Dog US|Mad Season US|L7 US",
    "alternative rock": "Radiohead GB|The Smashing Pumpkins US|R.E.M. US|Pixies US|Muse GB|Placebo GB|Red Hot Chili Peppers US|Jane's Addiction US|Sonic Youth US|The Cure GB|Garbage US|Aterciopelados CO|Café Tacvba MX",
    "indie rock": "Arctic Monkeys GB|The Strokes US|Interpol US|Franz Ferdinand GB|Arcade Fire CA|Modest Mouse US|The Killers US|Oasis GB|Blur GB|Pavement US|Bloc Party GB|Phoenix FR",
    "post-punk": "Joy Division GB|The Cure GB|Siouxsie and the Banshees GB|Bauhaus GB|The Sisters of Mercy GB|Gang of Four GB|Wire GB|Killing Joke GB|Molchat Doma BY|Fontaines D.C. IE|IDLES GB|Echo & the Bunnymen GB",
    "rock en español": "Soda Stereo AR|Caifanes MX|Héroes del Silencio ES|Los Prisioneros CL|Aterciopelados CO|Enanitos Verdes AR|Maná MX|Café Tacvba MX|Charly García AR|Los Fabulosos Cadillacs AR|Hombres G ES|Kraken CO|Andrés Calamaro AR|La Ley CL|Jaguares MX|Diamante Eléctrico CO",
    "hard rock": "AC/DC AU|Guns N' Roses US|Led Zeppelin GB|Deep Purple GB|Aerosmith US|Van Halen US|KISS US|Scorpions DE|Whitesnake GB|Bon Jovi US|Def Leppard GB|Airbourne AU",
    "classic rock": "The Rolling Stones GB|The Beatles GB|Queen GB|The Who GB|Creedence Clearwater Revival US|The Doors US|Lynyrd Skynyrd US|ZZ Top US|Fleetwood Mac GB|Eagles US|The Kinks GB|Chuck Berry US|Elvis Presley US",
    "progressive rock": "Pink Floyd GB|Yes GB|Genesis GB|King Crimson GB|Rush CA|Jethro Tull GB|Camel GB|Emerson, Lake & Palmer GB|Porcupine Tree GB|Premiata Forneria Marconi IT|Marillion GB|Tool US",
    "pop rock": "Maroon 5 US|Coldplay GB|The Police GB|OneRepublic US|Matchbox Twenty US|Roxette SE|Juanes CO|Morat CO|Goo Goo Dolls US|Train US|Imagine Dragons US|Reik MX",
    "rock": "Queen GB|The Rolling Stones GB|Led Zeppelin GB|Nirvana US|AC/DC AU|U2 IE|Foo Fighters US|Soda Stereo AR|Pink Floyd GB|Guns N' Roses US|Radiohead GB|Scorpions DE|Héroes del Silencio ES|Caifanes MX|Aterciopelados CO",
    # ---- electronic
    "synthwave": "Kavinsky FR|The Midnight US|Carpenter Brut FR|Perturbator FR|FM-84 GB|Gunship GB|Timecop1983 NL|Com Truise US|Mitch Murder SE|Depeche Mode GB",
    "dubstep": "Skrillex US|Skream GB|Benga GB|Rusko GB|Excision CA|Zeds Dead CA|Burial GB|Digital Mystikz GB|Subtronics US|Flux Pavilion GB|Virtual Riot DE",
    "drum and bass": "Pendulum AU|Sub Focus GB|Chase & Status GB|Goldie GB|Roni Size GB|Netsky BE|Noisia NL|LTJ Bukem GB|Andy C GB|High Contrast GB|DJ Marky BR",
    "techno": "Jeff Mills US|Carl Cox GB|Richie Hawtin CA|Charlotte de Witte BE|Amelie Lens BE|Adam Beyer SE|Derrick May US|Juan Atkins US|Nina Kraviz RU|Paul Kalkbrenner DE|Ben Klock DE",
    "house": "Frankie Knuckles US|Daft Punk FR|Masters At Work US|Disclosure GB|Black Coffee ZA|Kerri Chandler US|Robin Schulz DE|Duke Dumont GB|FISHER AU|Purple Disco Machine DE|Larry Heard US|Basement Jaxx GB",
    "trance": "Armin van Buuren NL|Tiësto NL|Paul van Dyk DE|Above & Beyond GB|Ferry Corsten NL|ATB DE|Aly & Fila EG|Paul Oakenfold GB|Infected Mushroom IL|Markus Schulz DE|Gareth Emery GB",
    "edm": "Avicii SE|Martin Garrix NL|Swedish House Mafia SE|David Guetta FR|Calvin Harris GB|Marshmello US|Zedd DE|Hardwell NL|Steve Aoki US|deadmau5 CA|Alan Walker NO|Kygo NO",
    "ambient": "Brian Eno GB|Aphex Twin GB|Stars of the Lid US|Tycho US|Boards of Canada GB|Massive Attack GB|Portishead GB|Nils Frahm DE|Biosphere NO|Air FR|Nicola Cruz EC",
    "electronic": "Kraftwerk DE|Daft Punk FR|The Chemical Brothers GB|The Prodigy GB|Justice FR|Jean-Michel Jarre FR|Moby US|Underworld GB|Fatboy Slim GB|Bomba Estéreo CO|Röyksopp NO|Bicep GB",
    # ---- hip hop / urban
    "drill": "Chief Keef US|Pop Smoke US|Headie One GB|Digga D GB|Central Cee GB|Lil Durk US|Fivio Foreign US|King Von US|Russ Millions GB|Morad ES",
    "trap": "Future US|Travis Scott US|Migos US|Gucci Mane US|Young Thug US|21 Savage US|T.I. US|Lil Uzi Vert US|Playboi Carti US|Juice WRLD US|Lil Peep US",
    "rap en español": "Canserbero VE|Residente PR|Calle 13 PR|Kase.O ES|Violadores del Verso ES|Nach ES|SFDK ES|Cartel de Santa MX|Control Machete MX|Alcolirykoz CO|La Etnnia CO|Ali Aka Mind CO|Ana Tijoux CL|Tiro de Gracia CL|Wos AR|Trueno AR|Nanpa Básico CO|Vico C PR|Orishas CU",
    "gangsta rap": "N.W.A US|Ice Cube US|Snoop Dogg US|Dr. Dre US|2Pac US|Eazy-E US|Geto Boys US|The Notorious B.I.G. US|Cypress Hill US|Warren G US|50 Cent US",
    "grime": "Skepta GB|Stormzy GB|Wiley GB|Dizzee Rascal GB|Kano GB|JME GB|Lethal Bizzle GB|Ghetts GB|D Double E GB|Bugzy Malone GB",
    "boom bap": "A Tribe Called Quest US|Gang Starr US|Wu-Tang Clan US|Nas US|Mobb Deep US|Pete Rock US|De La Soul US|Joey Bada$$ US|KRS-One US|The Roots US|Black Star US|Run–D.M.C. US",
    "hip hop": "JAY-Z US|Kendrick Lamar US|Eminem US|Kanye West US|OutKast US|Nas US|Snoop Dogg US|Drake CA|J. Cole US|Beastie Boys US|MC Solaar FR|IAM FR|Cypress Hill US|Canserbero VE|Residente PR",
    "latin trap": "Bad Bunny PR|Anuel AA PR|Eladio Carrión PR|Myke Towers PR|Duki AR|Bryant Myers PR|Jhayco PR|Khea AR|Blessd CO|Noriel PR",
    "dembow": "El Alfa DO|Tokischa DO|Rochy RD DO|Bulin 47 DO|Chimbala DO|El Mayor Clasico DO|Kiko El Crazy DO|Angel Dior DO",
    "reggaeton": "Daddy Yankee PR|Don Omar PR|Wisin & Yandel PR|Tego Calderón PR|Karol G CO|J Balvin CO|Maluma CO|Ozuna PR|Bad Bunny PR|Nicky Jam PR|Ivy Queen PR|Feid CO|Zion & Lennox PR|Rauw Alejandro PR",
    # ---- latin
    "salsa": "Héctor Lavoe PR|Willie Colón US|Rubén Blades PA|Celia Cruz CU|El Gran Combo de Puerto Rico PR|Grupo Niche CO|Joe Arroyo CO|Fruko y Sus Tesos CO|Oscar D'León VE|Marc Anthony US|Gilberto Santa Rosa PR|Los Van Van CU|Guayacán Orquesta CO|La 33 CO",
    "merengue": "Juan Luis Guerra 4.40 DO|Wilfrido Vargas DO|Elvis Crespo PR|Johnny Ventura DO|Los Hermanos Rosario DO|Eddy Herrera DO|Sergio Vargas DO|Milly Quezada DO|Olga Tañón PR|Oro Sólido US|Proyecto Uno US",
    "bachata": "Romeo Santos US|Aventura US|Prince Royce US|Juan Luis Guerra 4.40 DO|Monchy & Alexandra DO|Anthony Santos DO|Frank Reyes DO|Luis Vargas DO|Zacarías Ferreira DO|Raulín Rodríguez DO|Grupo Extra ES",
    "champeta": "Kevin Florez CO|Mr Black CO|Charles King CO|Zaider CO|Twister El Rey CO|Louis Towers CO|Viviano Torres CO|Elio Boom CO|El Afinaito CO",
    "cumbia": "Los Ángeles Azules MX|Totó la Momposina CO|Andrés Landero CO|La Sonora Dinamita CO|Lucho Bermúdez CO|Pastor López VE|Rodolfo Aicardi CO|Celso Piña MX|Los Mirlos PE|Grupo 5 PE|Damas Gratis AR|Ráfaga AR|Américo CL|Los Gaiteros de San Jacinto CO",
    "vallenato": "Diomedes Díaz CO|Carlos Vives CO|Los Diablitos CO|Binomio de Oro de América CO|Jorge Celedón CO|Silvestre Dangond CO|Alejo Durán CO|Rafael Orozco CO|Los Inquietos del Vallenato CO|Peter Manjarrés CO|Iván Villazón CO",
    "bolero": "Los Panchos MX|Luis Miguel MX|Armando Manzanero MX|Olga Guillot CU|Lucho Gatica CL|Julio Jaramillo EC|Benny Moré CU|Omara Portuondo CU|Silvio Rodríguez CU|Pablo Milanés CU|Alci Acosta CO",
    "regional mexicano": "Vicente Fernández MX|José Alfredo Jiménez MX|Pedro Infante MX|Los Tigres del Norte MX|Christian Nodal MX|Peso Pluma MX|Natanael Cano MX|Grupo Firme MX|Banda MS de Sergio Lizárraga MX|Antonio Aguilar MX|Calibre 50 MX|Ramón Ayala MX|Jenni Rivera US",
    "tango": "Carlos Gardel AR|Astor Piazzolla AR|Aníbal Troilo AR|Osvaldo Pugliese AR|Julio Sosa UY|Roberto Goyeneche AR|Adriana Varela AR|Juan D'Arienzo AR|Carlos Di Sarli AR|Gotan Project FR|Bajofondo AR",
    "bossa nova": "João Gilberto BR|Antônio Carlos Jobim BR|Astrud Gilberto BR|Vinícius de Moraes BR|Nara Leão BR|Sérgio Mendes BR|Roberto Menescal BR|Baden Powell BR|Toquinho BR|Marcos Valle BR|Lisa Ono JP|Stan Getz US",
    "mpb": "Caetano Veloso BR|Gilberto Gil BR|Chico Buarque BR|Elis Regina BR|Milton Nascimento BR|Gal Costa BR|Maria Bethânia BR|Djavan BR|Marisa Monte BR|Jorge Ben Jor BR|Os Mutantes BR|Novos Baianos BR",
    "samba": "Cartola BR|Zeca Pagodinho BR|Beth Carvalho BR|Martinho da Vila BR|Alcione BR|Clara Nunes BR|Paulinho da Viola BR|Fundo de Quintal BR|Jorge Aragão BR|Arlindo Cruz BR|Noel Rosa BR|Adoniran Barbosa BR",
    "axé": "Ivete Sangalo BR|Daniela Mercury BR|Chiclete com Banana BR|Banda Eva BR|Claudia Leitte BR|É O Tchan BR|Olodum BR|Asa de Águia BR|Timbalada BR|Netinho BR",
    "forró": "Luiz Gonzaga BR|Dominguinhos BR|Falamansa BR|Wesley Safadão BR|Aviões do Forró BR|Alceu Valença BR|Elba Ramalho BR|Trio Nordestino BR|Calcinha Preta BR|João Gomes BR",
    "sertanejo": "Jorge & Mateus BR|Marília Mendonça BR|Zezé Di Camargo & Luciano BR|Chitãozinho & Xororó BR|Gusttavo Lima BR|Luan Santana BR|Henrique & Juliano BR|Michel Teló BR|Maiara & Maraisa BR|Ana Castela BR",
    "funk carioca": "Anitta BR|Ludmilla BR|MC Kevinho BR|MC Fioti BR|Valesca Popozuda BR|Dennis DJ BR|MC Livinho BR|Kevin O Chris BR|Bonde do Tigrão BR|Pedro Sampaio BR",
    "flamenco": "Paco de Lucía ES|Camarón de la Isla ES|Enrique Morente ES|Tomatito ES|Niña Pastori ES|Vicente Amigo ES|José Mercé ES|Estrella Morente ES|Diego El Cigala ES|Ketama ES|Gipsy Kings FR",
    "fado": "Amália Rodrigues PT|Mariza PT|Ana Moura PT|Carminho PT|Camané PT|Dulce Pontes PT|Cristina Branco PT|Mísia PT|Carlos do Carmo PT|Madredeus PT",
    "tropical": "Juan Luis Guerra 4.40 DO|Carlos Vives CO|Joe Arroyo CO|La Sonora Dinamita CO|Elvis Crespo PR|Oscar D'León VE|Wilfrido Vargas DO|Los Melódicos VE|La Billo's Caracas Boys VE|Gente de Zona CU|ChocQuibTown CO",
    "latin": "Carlos Vives CO|Shakira CO|Santana US|Juanes CO|Celia Cruz CU|Gipsy Kings FR|Buena Vista Social Club CU|Rubén Blades PA|Natalia Lafourcade MX|Caetano Veloso BR|Mercedes Sosa AR|Juan Luis Guerra 4.40 DO",
    # ---- pop and the rest
    "latin pop": "Shakira CO|Luis Miguel MX|Ricky Martin PR|Enrique Iglesias ES|Alejandro Sanz ES|Juanes CO|Laura Pausini IT|Sebastián Yatra CO|Thalía MX|Chayanne PR|Andrés Cepeda CO|Camilo CO|Julieta Venegas MX|Franco De Vita VE",
    "christian": "Marcos Witt MX|Jesús Adrián Romero MX|Hillsong Worship AU|Alex Campos CO|Chris Tomlin US|Casting Crowns US|Elevation Worship US|Christine D'Clario PR|Miel San Marcos GT|Lauren Daigle US|Michael W. Smith US|Kirk Franklin US",
    "k-pop": "BTS KR|BLACKPINK KR|TWICE KR|EXO KR|Stray Kids KR|SEVENTEEN KR|Red Velvet KR|aespa KR|NewJeans KR|BIGBANG KR|ITZY KR|PSY KR",
    "dance pop": "Madonna US|Lady Gaga US|Dua Lipa GB|Kylie Minogue AU|Britney Spears US|Robyn SE|Katy Perry US|Rihanna BB|Ace of Base SE|INNA RO|Jessie Ware GB",
    "indie pop": "Belle and Sebastian GB|Lana Del Rey US|Beach House US|MGMT US|Foster the People US|The 1975 GB|Clairo US|Men I Trust CA|Cigarettes After Sex US|Of Monsters and Men IS|Phoenix FR",
    "asian pop": "Hikaru Utada JP|Jay Chou TW|Faye Wong HK|Teresa Teng TW|YOASOBI JP|Ayumi Hamasaki JP|Perfume JP|Jacky Cheung HK|G.E.M. HK|JJ Lin SG|Kenshi Yonezu JP|Official HIGE DANdism JP|Mayday TW",
    "pop": "Michael Jackson US|Taylor Swift US|Ariana Grande US|Ed Sheeran GB|Adele GB|ABBA SE|Madonna US|Bruno Mars US|Shakira CO|Billie Eilish US|The Weeknd CA|Dua Lipa GB|Harry Styles GB",
    "r&b": "Beyoncé US|Usher US|Alicia Keys US|Mary J. Blige US|D'Angelo US|Erykah Badu US|SZA US|Frank Ocean US|Aaliyah US|Boyz II Men US|TLC US|Jorja Smith GB",
    "soul": "Aretha Franklin US|Otis Redding US|Marvin Gaye US|Stevie Wonder US|Al Green US|Sam Cooke US|Etta James US|The Supremes US|Amy Winehouse GB|Curtis Mayfield US|Nina Simone US|Bill Withers US",
    "funk": "James Brown US|Parliament US|Funkadelic US|Sly & The Family Stone US|Earth, Wind & Fire US|Kool & The Gang US|Tower of Power US|The Meters US|Bootsy Collins US|Jamiroquai GB|Vulfpeck US|Chic US",
    "disco": "Bee Gees GB|Donna Summer US|Chic US|Gloria Gaynor US|Boney M. DE|ABBA SE|Village People US|KC & The Sunshine Band US|Sylvester US|Sister Sledge US|Cerrone FR|The Trammps US",
    "jazz": "Miles Davis US|John Coltrane US|Louis Armstrong US|Duke Ellington US|Ella Fitzgerald US|Billie Holiday US|Dave Brubeck US|Thelonious Monk US|Herbie Hancock US|Chet Baker US|Django Reinhardt FR|Norah Jones US|Kamasi Washington US",
    "blues": "B.B. King US|Muddy Waters US|Howlin' Wolf US|Robert Johnson US|John Lee Hooker US|Stevie Ray Vaughan US|Buddy Guy US|Albert King US|Bessie Smith US|Joe Bonamassa US|Rory Gallagher IE|Gary Clark Jr. US",
    "reggae": "Bob Marley & The Wailers JM|Peter Tosh JM|Burning Spear JM|Jimmy Cliff JM|Toots & The Maytals JM|Steel Pulse GB|UB40 GB|Alpha Blondy CI|Damian Marley JM|Chronixx JM|Los Cafres AR|Gondwana CL|Cultura Profética PR|Shaggy JM",
    "ska": "The Specials GB|Madness GB|The Skatalites JM|Desmond Dekker JM|The Selecter GB|Bad Manners GB|Los Fabulosos Cadillacs AR|Ska-P ES|Panteón Rococó MX|Prince Buster JM|Tokyo Ska Paradise Orchestra JP",
    "country": "Johnny Cash US|Dolly Parton US|Willie Nelson US|Hank Williams US|Garth Brooks US|Shania Twain CA|Alan Jackson US|George Strait US|Chris Stapleton US|Luke Combs US|Keith Urban AU|Kacey Musgraves US",
    "folk": "Bob Dylan US|Joan Baez US|Simon & Garfunkel US|Nick Drake GB|Mercedes Sosa AR|Violeta Parra CL|Atahualpa Yupanqui AR|Inti-Illimani CL|Los Kjarkas BO|Woody Guthrie US|The Dubliners IE|Fleet Foxes US|Jorge Velosa CO",
    "classical": "Yo-Yo Ma US|Berliner Philharmoniker DE|Glenn Gould CA|Martha Argerich AR|Luciano Pavarotti IT|Andrea Bocelli IT|Lang Lang CN|London Symphony Orchestra GB|Wiener Philharmoniker AT|Hans Zimmer DE|Ludovico Einaudi IT|Maria Callas GR",
}
SEEDS: dict[str, list[tuple[str, str]]] = {
    k: [(e[:-3], e[-2:]) for e in v.split("|")] for k, v in _RAW.items()}


def seeds(style_key: str, cc: str = "") -> list[tuple[str, str]]:
    """(artist, country) known for a style; a whole family when the style is the
    family itself ("metal"); with a country, only from there."""
    from . import styles as ST
    from .regions import within
    out = list(SEEDS.get(style_key, ()))
    d = ST.BY_KEY.get(style_key)
    if d and not d[2]:                                   # "metal", "rock", "hip hop": all of it
        rest = [SEEDS.get(x[0], []) for x in ST.DEFS if x[1] == d[1] and x[0] != style_key]
        for n in range(max((len(r) for r in rest), default=0)):
            out += [r[n] for r in rest if n < len(r)]
    seen, uniq = set(), []
    for a, c in out:
        if a not in seen and within(c, cc):
            seen.add(a)
            uniq.append((a, c))
    return uniq


def seeds_from(place: str, family: str = "") -> list[tuple[str, str]]:
    """(artist, country) known from a country or region, of any style or of one family,
    taking turns between styles."""
    from . import styles as ST
    from .regions import within
    fams: dict[str, list] = {}
    for d in ST.DEFS:
        if not family or d[1] == family:
            fams.setdefault(d[1], []).append([r for r in SEEDS.get(d[0], ()) if within(r[1], place)])
    # a style of each family in turn: metal has many, and they'd fill it all
    rows = [[r for n in range(max(map(len, ls), default=0)) for l in ls if n < len(l) for r in [l[n]]]
            for ls in fams.values()]
    out, seen = [], set()
    for n in range(max(map(len, rows), default=0)):
        for l in rows:
            if n < len(l) and l[n][0] not in seen:
                seen.add(l[n][0])
                out.append(l[n])
    return out


_KNOWN: dict[str, list[str]] = {}


def known_styles(artist: str) -> list[str]:
    """The styles an artist is listed under here, most telling first: the one where it
    comes highest; the broad ones ("rock", "metal") only if there's nothing finer."""
    from . import styles as ST
    from .explore import norm
    if not _KNOWN:
        place: dict[str, list] = {}
        for k, rows in SEEDS.items():
            for n, (a, _) in enumerate(rows):
                place.setdefault(norm(a), []).append((not ST.BY_KEY[k][2], n, k))
        _KNOWN.update({a: [k for broad, _, k in sorted(v) if not broad] or [k for _, _, k in sorted(v)]
                       for a, v in place.items() if a})
    return list(_KNOWN.get(norm(artist), ()))
