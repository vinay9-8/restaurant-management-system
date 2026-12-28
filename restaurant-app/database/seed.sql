-- Optional fictional sample menu. Run after schema.sql; safe to repeat.
INSERT INTO menu_items (name,description,price,category,image_url,available)
SELECT x.name,x.description,x.price,x.category,x.image_url,TRUE
FROM (
 SELECT 'Classic Pizza' AS name,'Golden crust, tomato, mozzarella and herbs.' AS description,249 AS price,'mains' AS category,'/reference-static/assets/photos/1513104890138-7c749659a591.webp' AS image_url
 UNION ALL SELECT 'Classic Burger','House sauce and crisp lettuce.',179,'mains','/reference-static/assets/photos/1568901346375-23c9450c58cd.webp'
 UNION ALL SELECT 'Grilled Special','Smoky, tender and bright house marinade.',299,'starters','/reference-static/assets/photos/1544025162-d76694265947.webp'
 UNION ALL SELECT 'Creamy Pasta','Silky sauce and herbs.',229,'mains','/reference-static/assets/photos/1473093295043-cdd812d0e601.webp'
 UNION ALL SELECT 'Paneer Tikka','Charred paneer with mint dip.',199,'starters','/reference-static/assets/photos/1567188040759-fb8a883dc6d8.webp'
 UNION ALL SELECT 'Chocolate Dessert','A decadent chocolate treat.',149,'desserts','/reference-static/assets/photos/1578985545062-69928b1d9587.webp'
) x WHERE NOT EXISTS (SELECT 1 FROM menu_items m WHERE m.name=x.name);
INSERT INTO restaurant_settings (id,name,promotion_text)
VALUES (1,'Spice Garden','Portfolio demo – no real orders') ON DUPLICATE KEY UPDATE id=id;
INSERT INTO gallery_items (image_url,caption,sort_order)
SELECT '/reference-static/assets/photos/1559339352-11d035aa65de.webp','Dining room',1
WHERE NOT EXISTS (SELECT 1 FROM gallery_items WHERE image_url='/reference-static/assets/photos/1559339352-11d035aa65de.webp');
