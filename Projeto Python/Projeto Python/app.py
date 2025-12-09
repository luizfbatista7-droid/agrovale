import os
from flask import Flask, render_template, request, redirect, url_for, flash, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

#- - - - - CONFIGURAÇÃO DO APP - - - - - #
app = Flask(__name__,
            static_folder='static',
            template_folder='templates')

# Determina o caminho absoluto para o diretório do projeto
basedir = os.path.abspath(os.path.dirname(__file__))

# Configuração do App
app.config['SECRET_KEY'] = 'uma-chave-secreta-muito-segura' # Trocar por uma chave segura em produção
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(basedir, 'database.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Inicialização das extensões
db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login' # Rota para a qual usuários não logados são redirecionados
login_manager.login_message = "Por favor, faça o login para acessar esta página."

# - - - - - MODELOS DO BANCO DE DADOS - - - - - #

class User(UserMixin, db.Model):
    """Modelo de Usuário"""
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    cargo = db.Column(db.String(50))
    setor = db.Column(db.String(50))
    password_hash = db.Column(db.String(128))
    
    machines = db.relationship('Machine', backref='responsible_user', lazy=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f'<User {self.nome}>'

class Machine(db.Model):
    """Modelo de Máquina Agrícola"""
    __tablename__ = 'machines'
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(100), nullable=False)
    codigo = db.Column(db.String(50), unique=True, nullable=False)
    setor = db.Column(db.String(50)) # Plantio, Colheita, Irrigação
    status = db.Column(db.String(50)) # Ativo, Manutenção, Inativo
    data_aquisicao = db.Column(db.Date)
    
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))

    def __repr__(self):
        return f'<Machine {self.nome}>'

# - - - - - FUNÇÃO DE CARREGAMENTO DE USUÁRIO - - - - - #

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))



# Context processor to inject current year into all templates
@app.context_processor
def inject_current_year():
    return {'current_year': datetime.now().year}

# - - - - - ROTAS PÚBLICAS - - - - - #

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/contato')
def contato():
    return render_template('contato.html')

@app.route('/favicon.ico')
def favicon():
    return send_from_directory(app.static_folder, 'favicon.ico')
    
# - - - - - ROTAS DE AUTENTICAÇÃO E CADASTRO - - - - - #
# (Serão implementadas a seguir)
@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        user = User.query.filter_by(email=email).first()

        if user and user.check_password(password):
            login_user(user)
            flash('Login realizado com sucesso!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Email ou senha inválidos.', 'danger')
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Você foi desconectado com sucesso.', 'info')
    return redirect(url_for('index'))

@app.route('/cadastro', methods=['GET', 'POST'])
def cadastro():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    if request.method == 'POST':
        nome = request.form.get('nome')
        email = request.form.get('email')
        cargo = request.form.get('cargo')
        setor = request.form.get('setor')
        password = request.form.get('password')

        # Verifica se o email já existe
        if User.query.filter_by(email=email).first():
            flash('Este email já está cadastrado. Tente fazer login.', 'warning')
            return redirect(url_for('cadastro'))

        new_user = User(
            nome=nome,
            email=email,
            cargo=cargo,
            setor=setor
        )
        new_user.set_password(password)
        db.session.add(new_user)
        db.session.commit()

        flash('Cadastro realizado com sucesso! Faça o login.', 'success')
        return redirect(url_for('login'))

    return render_template('cadastro.html')





@app.route('/dashboard')
@login_required
def dashboard():
    return render_template('dashboard.html')
@app.route('/maquinas')
@login_required
def list_machines():
    machines = Machine.query.all()
    return render_template('maquinas.html', machines=machines)

@app.route('/maquinas/add', methods=['GET', 'POST'])
@login_required
def add_machine():
    users = User.query.all()
    if request.method == 'POST':
        nome = request.form.get('nome')
        codigo = request.form.get('codigo')
        setor = request.form.get('setor')
        status = request.form.get('status')
        data_aquisicao_str = request.form.get('data_aquisicao')
        user_id = request.form.get('user_id')

        data_aquisicao = None
        if data_aquisicao_str:
            try:
                data_aquisicao = datetime.strptime(data_aquisicao_str, '%Y-%m-%d').date()
            except ValueError:
                flash('Formato de data inválido.', 'danger')
                return render_template('maquina_form.html', users=users)

        if Machine.query.filter_by(codigo=codigo).first():
            flash('Já existe uma máquina com este código de identificação.', 'danger')
            return render_template('maquina_form.html', users=users)

        new_machine = Machine(
            nome=nome,
            codigo=codigo,
            setor=setor,
            status=status,
            data_aquisicao=data_aquisicao,
            user_id=user_id if user_id else None
        )
        db.session.add(new_machine)
        db.session.commit()
        flash('Máquina adicionada com sucesso!', 'success')
        return redirect(url_for('list_machines'))
    return render_template('maquina_form.html', users=users)

@app.route('/maquinas/edit/<int:machine_id>', methods=['GET', 'POST'])
@login_required
def edit_machine(machine_id):
    machine = db.session.get(Machine, machine_id)
    if not machine:
        flash('Máquina não encontrada.', 'danger')
        return redirect(url_for('list_machines'))

    users = User.query.all()

    if request.method == 'POST':
        machine.nome = request.form.get('nome')
        machine.codigo = request.form.get('codigo')
        machine.setor = request.form.get('setor')
        machine.status = request.form.get('status')
        data_aquisicao_str = request.form.get('data_aquisicao')
        machine.user_id = request.form.get('user_id') if request.form.get('user_id') else None

        if data_aquisicao_str:
            try:
                machine.data_aquisicao = datetime.strptime(data_aquisicao_str, '%Y-%m-%d').date()
            except ValueError:
                flash('Formato de data inválido.', 'danger')
                return render_template('maquina_form.html', machine=machine, users=users)
        else:
            machine.data_aquisicao = None # Caso a data seja removida

        # Verifica se o código já existe para outra máquina
        existing_machine = Machine.query.filter_by(codigo=machine.codigo).first()
        if existing_machine and existing_machine.id != machine.id:
            flash('Já existe outra máquina com este código de identificação.', 'danger')
            return render_template('maquina_form.html', machine=machine, users=users)

        db.session.commit()
        flash('Máquina atualizada com sucesso!', 'success')
        return redirect(url_for('list_machines'))
    
    return render_template('maquina_form.html', machine=machine, users=users)

@app.route('/maquinas/delete/<int:machine_id>', methods=['POST'])
@login_required
def delete_machine(machine_id):
    machine = db.session.get(Machine, machine_id)
    if not machine:
        flash('Máquina não encontrada.', 'danger')
        return redirect(url_for('list_machines'))
    
    db.session.delete(machine)
    db.session.commit()
    flash('Máquina excluída com sucesso!', 'success')
    return redirect(url_for('list_machines'))

# - - - - - ROTAS DE GERENCIAMENTO DE USUÁRIOS - - - - - #

@app.route('/users')
@login_required
def list_users():
    users = User.query.all()
    return render_template('gerenciar_usuarios.html', users=users)


@app.route('/users/add', methods=['GET', 'POST'])
@login_required
def add_user():
    if request.method == 'POST':
        nome = request.form.get('nome')
        email = request.form.get('email')
        cargo = request.form.get('cargo')
        setor = request.form.get('setor')
        password = request.form.get('password') # Senha para o novo usuário

        if not (nome and email and cargo and setor and password):
            flash('Todos os campos são obrigatórios.', 'danger')
            return render_template('usuario_form.html')

        if User.query.filter_by(email=email).first():
            flash('Este email já está cadastrado.', 'warning')
            return render_template('usuario_form.html')

        new_user = User(
            nome=nome,
            email=email,
            cargo=cargo,
            setor=setor
        )
        new_user.set_password(password)
        db.session.add(new_user)
        db.session.commit()
        flash('Usuário adicionado com sucesso!', 'success')
        return redirect(url_for('list_users'))
    
    return render_template('usuario_form.html')

@app.route('/users/edit/<int:user_id>', methods=['GET', 'POST'])
@login_required
def edit_user(user_id):
    user = db.session.get(User, user_id)
    if not user:
        flash('Usuário não encontrado.', 'danger')
        return redirect(url_for('list_users'))

    if request.method == 'POST':
        user.nome = request.form.get('nome')
        user.email = request.form.get('email')
        user.cargo = request.form.get('cargo')
        user.setor = request.form.get('setor')

        # Verificar se o email já existe para outro usuário
        existing_user_with_email = User.query.filter_by(email=user.email).first()
        if existing_user_with_email and existing_user_with_email.id != user.id:
            flash('Este email já está sendo usado por outro usuário.', 'danger')
            return render_template('usuario_form.html', user=user)

        db.session.commit()
        flash('Dados do usuário atualizados com sucesso!', 'success')
        return redirect(url_for('list_users'))
    
    return render_template('usuario_form.html', user=user)

@app.route('/users/delete/<int:user_id>', methods=['POST'])
@login_required
def delete_user(user_id):
    user = db.session.get(User, user_id)
    if not user:
        flash('Usuário não encontrado.', 'danger')
        return redirect(url_for('list_users'))
    
    # Prevenir que o usuário atualmente logado se exclua
    if current_user.id == user.id:
        flash('Você não pode excluir sua própria conta enquanto estiver logado.', 'danger')
        return redirect(url_for('list_users'))

    db.session.delete(user)
    db.session.commit()
    flash('Usuário excluído com sucesso!', 'success')
    return redirect(url_for('list_users'))

@app.route('/users/reset-password/<int:user_id>', methods=['POST'])
@login_required
def reset_password(user_id):
    user = db.session.get(User, user_id)
    if not user:
        flash('Usuário não encontrado.', 'danger')
        return redirect(url_for('list_users'))
    
    new_password = request.form.get('new_password')
    confirm_password = request.form.get('confirm_password')

    if new_password != confirm_password:
        flash('As senhas não coincidem. Tente novamente.', 'danger')
    else:
        user.set_password(new_password)
        db.session.commit()
        flash(f'Senha do usuário {user.nome} redefinida com sucesso!', 'success')
    
    return redirect(url_for('list_users'))


# - - - - - EXECUÇÃO DO APP - - - - - #

if __name__ == '__main__':
    with app.app_context():
        # Cria as tabelas do banco de dados se não existirem
        db.create_all()
        print("Banco de dados inicializado.")
    app.run(debug=False, port=5007 ,host="0.0.0.0")
