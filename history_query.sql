SELECT p.id, u.name AS user_name, p.msg_type AS type,
       CASE WHEN p.is_spam THEN 'SPAM' ELSE 'SAFE' END AS result,
       p.confidence, p.message, p.reasons, p.created_at
FROM predictions p
JOIN users u ON u.id = p.user_id
ORDER BY p.created_at DESC;
