-- ข้อมูลเริ่มต้นสำหรับระบบแจ้งซ่อมคอมพิวเตอร์ (รันซ้ำได้ ไม่สร้างข้อมูลซ้ำ)
SET NAMES utf8mb4;

-- ===== ช่องทางการแจ้ง (Request sources) =====
UPDATE glpi_requesttypes SET name='แจ้งออนไลน์ (เว็บ)'          WHERE id=1;
UPDATE glpi_requesttypes SET name='อีเมล'                       WHERE id=2;
UPDATE glpi_requesttypes SET name='โทรศัพท์'                    WHERE id=3;
UPDATE glpi_requesttypes SET name='Walk-in (มาแจ้งที่จุดบริการ)' WHERE id=4;
UPDATE glpi_requesttypes SET name='บันทึกข้อความ/เอกสาร'        WHERE id=5;
UPDATE glpi_requesttypes SET name='อื่น ๆ'                      WHERE id=6;
INSERT INTO glpi_requesttypes (name,is_active,is_ticketheader,is_itilfollowup,comment,date_creation,date_mod)
SELECT * FROM (SELECT 'สแกน QR Code ที่เครื่อง' n,1 a,1 b,1 c,'ผู้ใช้สแกน QR ที่ติดบนเครื่องเพื่อแจ้งซ่อม' d,NOW() e,NOW() f) t
WHERE NOT EXISTS (SELECT 1 FROM glpi_requesttypes WHERE name=t.n);
INSERT INTO glpi_requesttypes (name,is_active,is_ticketheader,is_itilfollowup,comment,date_creation,date_mod)
SELECT * FROM (SELECT 'ช่างพบระหว่างตรวจเช็ก (PM)' n,1 a,1 b,1 c,'ช่างเปิดงานเองระหว่างบำรุงรักษาตามรอบ' d,NOW() e,NOW() f) t
WHERE NOT EXISTS (SELECT 1 FROM glpi_requesttypes WHERE name=t.n);

-- ===== หมวดหมู่งานซ่อม (ITIL categories) 2 ระดับ =====
DROP TEMPORARY TABLE IF EXISTS tmp_cat;
CREATE TEMPORARY TABLE tmp_cat (parent VARCHAR(100), child VARCHAR(100), code VARCHAR(20));
INSERT INTO tmp_cat VALUES
 ('ฮาร์ดแวร์คอมพิวเตอร์',NULL,'HW'),
 ('ฮาร์ดแวร์คอมพิวเตอร์','เปิดไม่ติด / ดับเอง','HW01'),
 ('ฮาร์ดแวร์คอมพิวเตอร์','จอภาพไม่แสดงผล','HW02'),
 ('ฮาร์ดแวร์คอมพิวเตอร์','เครื่องช้า / ค้าง','HW03'),
 ('ฮาร์ดแวร์คอมพิวเตอร์','คีย์บอร์ด / เมาส์','HW04'),
 ('ฮาร์ดแวร์คอมพิวเตอร์','ฮาร์ดดิสก์ / SSD','HW05'),
 ('ฮาร์ดแวร์คอมพิวเตอร์','โน้ตบุ๊ก (แบตเตอรี่ / อแดปเตอร์)','HW06'),
 ('เครื่องพิมพ์และสแกนเนอร์',NULL,'PR'),
 ('เครื่องพิมพ์และสแกนเนอร์','พิมพ์ไม่ออก','PR01'),
 ('เครื่องพิมพ์และสแกนเนอร์','กระดาษติด','PR02'),
 ('เครื่องพิมพ์และสแกนเนอร์','หมึก / โทนเนอร์','PR03'),
 ('เครื่องพิมพ์และสแกนเนอร์','สแกนไม่ได้','PR04'),
 ('ซอฟต์แวร์',NULL,'SW'),
 ('ซอฟต์แวร์','Windows / ระบบปฏิบัติการ','SW01'),
 ('ซอฟต์แวร์','Microsoft Office','SW02'),
 ('ซอฟต์แวร์','ขอติดตั้งโปรแกรม','SW03'),
 ('ซอฟต์แวร์','ไวรัส / มัลแวร์','SW04'),
 ('ซอฟต์แวร์','โปรแกรมภายในองค์กร','SW05'),
 ('เครือข่ายและอินเทอร์เน็ต',NULL,'NW'),
 ('เครือข่ายและอินเทอร์เน็ต','อินเทอร์เน็ตใช้ไม่ได้','NW01'),
 ('เครือข่ายและอินเทอร์เน็ต','Wi-Fi','NW02'),
 ('เครือข่ายและอินเทอร์เน็ต','แชร์ไฟล์ / ไดรฟ์กลาง','NW03'),
 ('บัญชีผู้ใช้และอีเมล',NULL,'AC'),
 ('บัญชีผู้ใช้และอีเมล','ลืมรหัสผ่าน / บัญชีถูกล็อก','AC01'),
 ('บัญชีผู้ใช้และอีเมล','ขอสร้างบัญชีใหม่','AC02'),
 ('บัญชีผู้ใช้และอีเมล','อีเมลรับ-ส่งไม่ได้','AC03'),
 ('งานบำรุงรักษาตามรอบ (PM)',NULL,'PM'),
 ('งานบำรุงรักษาตามรอบ (PM)','ทำความสะอาด / ตรวจเช็กเครื่อง','PM01'),
 ('งานบำรุงรักษาตามรอบ (PM)','อัปเดตระบบ / แพตช์','PM02'),
 ('งานบำรุงรักษาตามรอบ (PM)','สำรองข้อมูล','PM03');

INSERT INTO glpi_itilcategories (entities_id,is_recursive,itilcategories_id,name,completename,code,level,is_helpdeskvisible,date_creation,date_mod)
SELECT 0,1,0,t.parent,t.parent,t.code,1,1,NOW(),NOW() FROM tmp_cat t
WHERE t.child IS NULL AND NOT EXISTS (SELECT 1 FROM glpi_itilcategories c WHERE c.name=t.parent AND c.level=1);

INSERT INTO glpi_itilcategories (entities_id,is_recursive,itilcategories_id,name,completename,code,level,is_helpdeskvisible,date_creation,date_mod)
SELECT 0,1,p.id,t.child,CONCAT(t.parent,' > ',t.child),t.code,2,1,NOW(),NOW()
FROM tmp_cat t JOIN glpi_itilcategories p ON p.name=t.parent AND p.level=1
WHERE t.child IS NOT NULL AND NOT EXISTS (SELECT 1 FROM glpi_itilcategories c WHERE c.itilcategories_id=p.id AND c.name=t.child);

-- ===== ประเภทงานของช่าง (Task categories) =====
INSERT INTO glpi_taskcategories (entities_id,is_recursive,taskcategories_id,name,completename,level,is_active,is_helpdeskvisible,date_creation,date_mod)
SELECT 0,1,0,n,n,1,1,1,NOW(),NOW() FROM (
  SELECT 'ซ่อมหน้างาน (Onsite)' n UNION ALL SELECT 'ซ่อมทางไกล (Remote)' UNION ALL
  SELECT 'รับเครื่องเข้าซ่อมที่ศูนย์' UNION ALL SELECT 'ส่งซ่อมภายนอก / เคลมประกัน' UNION ALL
  SELECT 'เปลี่ยนอะไหล่' UNION ALL SELECT 'ส่งคืนเครื่องให้ผู้ใช้') t
WHERE NOT EXISTS (SELECT 1 FROM glpi_taskcategories c WHERE c.name=t.n);

-- ===== ประเภทการแก้ไข (Solution types) =====
INSERT INTO glpi_solutiontypes (name,entities_id,is_recursive,is_incident,is_request,is_problem,is_change,date_creation,date_mod)
SELECT n,0,1,1,1,1,1,NOW(),NOW() FROM (
  SELECT 'แก้ไขเรียบร้อย' n UNION ALL SELECT 'เปลี่ยนอะไหล่' UNION ALL SELECT 'ติดตั้ง / ตั้งค่าใหม่' UNION ALL
  SELECT 'ส่งซ่อมภายนอก' UNION ALL SELECT 'ซ่อมไม่ได้ / แนะนำจำหน่าย' UNION ALL SELECT 'แนะนำวิธีใช้งาน') t
WHERE NOT EXISTS (SELECT 1 FROM glpi_solutiontypes s WHERE s.name=t.n);

-- ===== ตัวอย่างสถานที่ (แก้เป็นอาคาร/ห้องจริงได้ในเมนู Setup > Dropdowns > Locations) =====
INSERT INTO glpi_locations (entities_id,is_recursive,locations_id,name,completename,level,building,date_creation,date_mod)
SELECT 0,1,0,n,n,1,n,NOW(),NOW() FROM (SELECT 'อาคาร 1' n UNION ALL SELECT 'อาคาร 2' UNION ALL SELECT 'ศูนย์ซ่อม IT') t
WHERE NOT EXISTS (SELECT 1 FROM glpi_locations l WHERE l.name=t.n);

-- ===== ให้บัญชีตั้งต้นใช้ภาษาตามค่าระบบ (ไทย) =====
UPDATE glpi_users SET language=NULL WHERE name IN ('tech','normal','post-only');

-- ===== แปลแบบฟอร์มแจ้งซ่อมออนไลน์ที่มากับ GLPI (เฉพาะที่ยังเป็นชื่อเดิม) =====
UPDATE glpi_forms_forms SET name='แจ้งซ่อม / แจ้งปัญหา', description='คอมพิวเตอร์ เครื่องพิมพ์ เน็ตเวิร์ก หรือโปรแกรมมีปัญหา แจ้งทีม IT ที่นี่' WHERE name='Report an issue';
UPDATE glpi_forms_forms SET name='ขอใช้บริการ IT', description='ขอติดตั้งโปรแกรม ขอบัญชีผู้ใช้ ขอย้าย/ติดตั้งเครื่อง' WHERE name='Request a service';
UPDATE glpi_forms_sections SET name='รายละเอียด' WHERE name='First section';
UPDATE glpi_forms_questions SET name='ความเร่งด่วน'                 WHERE name='Urgency';
UPDATE glpi_forms_questions SET name='หมวดหมู่ปัญหา'                WHERE name='Category';
UPDATE glpi_forms_questions SET name='เครื่องที่มีปัญหา'            WHERE name='User devices';
UPDATE glpi_forms_questions SET name='ผู้ติดตามเรื่อง'              WHERE name='Observers';
UPDATE glpi_forms_questions SET name='สถานที่ (อาคาร / ห้อง)'       WHERE name='Location';
UPDATE glpi_forms_questions SET name='หัวข้อ'                       WHERE name='Title';
UPDATE glpi_forms_questions SET name='อธิบายอาการ'                  WHERE name='Description';
UPDATE glpi_forms_questions SET name='แนบรูปภาพ / ไฟล์'             WHERE name='Attachments';
