-- =============================================================================
-- Banco de Dados: Gestão Financeira Pessoal
-- SGBD: MySQL 8.0+
-- =============================================================================

CREATE DATABASE IF NOT EXISTS gestao_financeira
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE gestao_financeira;

-- -----------------------------------------------------------------------------
-- Tabela: usuarios
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS usuarios (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nome VARCHAR(120) NOT NULL,
    username VARCHAR(60) NOT NULL UNIQUE,
    email VARCHAR(150) NOT NULL UNIQUE,
    senha_hash VARCHAR(255) NOT NULL,
    criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- -----------------------------------------------------------------------------
-- Tabela: categorias
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS categorias (
    id INT AUTO_INCREMENT PRIMARY KEY,
    usuario_id INT NOT NULL,
    nome VARCHAR(80) NOT NULL,
    tipo ENUM('Receita', 'Despesa') NOT NULL,
    cor VARCHAR(20) NOT NULL DEFAULT '#2563EB',
    CONSTRAINT fk_categoria_usuario
        FOREIGN KEY (usuario_id) REFERENCES usuarios(id)
        ON DELETE CASCADE,
    UNIQUE KEY uq_usuario_categoria (usuario_id, nome, tipo)
) ENGINE=InnoDB;

-- -----------------------------------------------------------------------------
-- Tabela: transacoes
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS transacoes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    usuario_id INT NOT NULL,
    categoria_id INT NOT NULL,
    tipo ENUM('Receita', 'Despesa') NOT NULL,
    descricao VARCHAR(200) NOT NULL,
    valor DECIMAL(12, 2) NOT NULL,
    data_transacao DATE NOT NULL,
    criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_transacao_usuario
        FOREIGN KEY (usuario_id) REFERENCES usuarios(id)
        ON DELETE CASCADE,
    CONSTRAINT fk_transacao_categoria
        FOREIGN KEY (categoria_id) REFERENCES categorias(id)
        ON DELETE RESTRICT,
    INDEX idx_transacao_usuario_data (usuario_id, data_transacao)
) ENGINE=InnoDB;

-- -----------------------------------------------------------------------------
-- Tabela: metas
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS metas (
    id INT AUTO_INCREMENT PRIMARY KEY,
    usuario_id INT NOT NULL,
    titulo VARCHAR(120) NOT NULL,
    valor_alvo DECIMAL(12, 2) NOT NULL,
    valor_atual DECIMAL(12, 2) NOT NULL DEFAULT 0.00,
    prazo DATE NULL,
    criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_meta_usuario
        FOREIGN KEY (usuario_id) REFERENCES usuarios(id)
        ON DELETE CASCADE
) ENGINE=InnoDB;

-- =============================================================================
-- Dados Iniciais de Demonstração (Usuário: admin | Senha: 123456)
-- =============================================================================
INSERT INTO usuarios (nome, username, email, senha_hash)
VALUES (
    'Administrador Demo',
    'admin',
    'admin@financas.local',
    'gestaofin2026$4047158e7e02311567c373af1066a501b674441f57b393cadfd6bbaff2e8c395'
)
ON DUPLICATE KEY UPDATE nome = VALUES(nome);

SET @uid = (SELECT id FROM usuarios WHERE username = 'admin' LIMIT 1);

INSERT IGNORE INTO categorias (usuario_id, nome, tipo, cor) VALUES
(@uid, 'Salário', 'Receita', '#16A34A'),
(@uid, 'Freelance', 'Receita', '#0D9488'),
(@uid, 'Investimentos', 'Receita', '#2563EB'),
(@uid, 'Alimentação', 'Despesa', '#DC2626'),
(@uid, 'Moradia', 'Despesa', '#EA580C'),
(@uid, 'Transporte', 'Despesa', '#D97706'),
(@uid, 'Lazer', 'Despesa', '#7C3AED'),
(@uid, 'Saúde', 'Despesa', '#DB2777'),
(@uid, 'Educação', 'Despesa', '#0284C7');

INSERT INTO transacoes (usuario_id, categoria_id, tipo, descricao, valor, data_transacao)
SELECT @uid, id, 'Receita', 'Salário Mensal', 5500.00, '2026-09-05' FROM categorias WHERE usuario_id = @uid AND nome = 'Salário' LIMIT 1;

INSERT INTO transacoes (usuario_id, categoria_id, tipo, descricao, valor, data_transacao)
SELECT @uid, id, 'Despesa', 'Aluguel Apartamento', 1800.00, '2026-09-10' FROM categorias WHERE usuario_id = @uid AND nome = 'Moradia' LIMIT 1;

INSERT INTO transacoes (usuario_id, categoria_id, tipo, descricao, valor, data_transacao)
SELECT @uid, id, 'Despesa', 'Supermercado', 780.50, '2026-09-14' FROM categorias WHERE usuario_id = @uid AND nome = 'Alimentação' LIMIT 1;

INSERT INTO transacoes (usuario_id, categoria_id, tipo, descricao, valor, data_transacao)
SELECT @uid, id, 'Receita', 'Salário Mensal', 5500.00, '2026-10-05' FROM categorias WHERE usuario_id = @uid AND nome = 'Salário' LIMIT 1;

INSERT INTO transacoes (usuario_id, categoria_id, tipo, descricao, valor, data_transacao)
SELECT @uid, id, 'Receita', 'Projeto Python Freelance', 1400.00, '2026-10-18' FROM categorias WHERE usuario_id = @uid AND nome = 'Freelance' LIMIT 1;

INSERT INTO transacoes (usuario_id, categoria_id, tipo, descricao, valor, data_transacao)
SELECT @uid, id, 'Despesa', 'Aluguel Apartamento', 1800.00, '2026-10-10' FROM categorias WHERE usuario_id = @uid AND nome = 'Moradia' LIMIT 1;

INSERT INTO transacoes (usuario_id, categoria_id, tipo, descricao, valor, data_transacao)
SELECT @uid, id, 'Despesa', 'Transporte e Combustível', 420.00, '2026-10-20' FROM categorias WHERE usuario_id = @uid AND nome = 'Transporte' LIMIT 1;

INSERT INTO transacoes (usuario_id, categoria_id, tipo, descricao, valor, data_transacao)
SELECT @uid, id, 'Receita', 'Salário Mensal', 5500.00, '2026-11-05' FROM categorias WHERE usuario_id = @uid AND nome = 'Salário' LIMIT 1;

INSERT INTO transacoes (usuario_id, categoria_id, tipo, descricao, valor, data_transacao)
SELECT @uid, id, 'Despesa', 'Aluguel Apartamento', 1800.00, '2026-11-10' FROM categorias WHERE usuario_id = @uid AND nome = 'Moradia' LIMIT 1;

INSERT INTO transacoes (usuario_id, categoria_id, tipo, descricao, valor, data_transacao)
SELECT @uid, id, 'Despesa', 'Supermercado e Feira', 910.00, '2026-11-12' FROM categorias WHERE usuario_id = @uid AND nome = 'Alimentação' LIMIT 1;

INSERT INTO transacoes (usuario_id, categoria_id, tipo, descricao, valor, data_transacao)
SELECT @uid, id, 'Despesa', 'Curso e Livros Técnicos', 320.00, '2026-11-16' FROM categorias WHERE usuario_id = @uid AND nome = 'Educação' LIMIT 1;

INSERT INTO transacoes (usuario_id, categoria_id, tipo, descricao, valor, data_transacao)
SELECT @uid, id, 'Despesa', 'Cinema e Restaurante', 280.00, '2026-11-22' FROM categorias WHERE usuario_id = @uid AND nome = 'Lazer' LIMIT 1;

INSERT INTO metas (usuario_id, titulo, valor_alvo, valor_atual, prazo) VALUES
(@uid, 'Reserva de Emergência', 15000.00, 9200.00, '2027-06-30'),
(@uid, 'Notebook Novo', 6000.00, 4100.00, '2027-02-28'),
(@uid, 'Viagem de Férias', 4500.00, 1800.00, '2027-12-15');
