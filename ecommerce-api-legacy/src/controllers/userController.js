class UserController {
    constructor(users) {
        this.users = users;
    }

    remove = async (req, res) => {
        await this.users.deleteById(req.params.id);
        res.send('Usuário deletado, mas as matrículas e pagamentos ficaram sujos no banco.');
    };
}

module.exports = UserController;
