const { ValidationError } = require('../models/errors');

function parseCheckout(body) {
    const { usr: name, eml: email, pwd: password, c_id: courseId, card } = body;
    if (!name || !email || !courseId || !card) throw new ValidationError('Bad Request');
    return { name, email, password, courseId, card };
}

class CheckoutController {
    constructor(checkoutService) {
        this.checkoutService = checkoutService;
    }

    create = async (req, res) => {
        const enrollmentId = await this.checkoutService.checkout(parseCheckout(req.body));
        res.status(200).json({ msg: 'Sucesso', enrollment_id: enrollmentId });
    };
}

module.exports = CheckoutController;
