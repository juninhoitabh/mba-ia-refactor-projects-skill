const { Router } = require('express');
const asyncHandler = require('../middlewares/asyncHandler');

function createRoutes({ checkoutController, reportController, userController }) {
    const router = Router();

    router.post('/api/checkout', asyncHandler(checkoutController.create));
    router.get('/api/admin/financial-report', asyncHandler(reportController.showFinancial));
    router.delete('/api/users/:id', asyncHandler(userController.remove));

    return router;
}

module.exports = createRoutes;
