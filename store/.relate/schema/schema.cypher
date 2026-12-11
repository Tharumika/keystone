CREATE CONSTRAINT `plant_key` FOR (n:`Plant`) REQUIRE (n.`network`, n.`name`) IS UNIQUE;
CREATE CONSTRAINT `pollinator_key` FOR (n:`Pollinator`) REQUIRE (n.`network`, n.`name`) IS UNIQUE;
