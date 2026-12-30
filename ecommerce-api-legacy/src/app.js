const express = require('express');
const { loadSettings } = require('./config/settings');
const Connection = require('./database/connection');
const { createSchema } = require('./database/schema');
const { seedDatabase } = require('./database/seed');
const UserModel = require('./models/userModel');
const CourseModel = require('./models/courseModel');
const EnrollmentModel = require('./models/enrollmentModel');
const { PaymentModel } = require('./models/paymentModel');
const AuditLogModel = require('./models/auditLogModel');
const FinancialReportModel = require('./models/financialReportModel');
const CheckoutService = require('./services/checkoutService');
const CheckoutController = require('./controllers/checkoutController');
const ReportController = require('./controllers/reportController');
const UserController = require('./controllers/userController');
const createRoutes = require('./routes');
const errorHandler = require('./middlewares/errorHandler');

function createApp(connection) {
    const users = new UserModel(connection);
    const checkoutService = new CheckoutService({
        connection,
        users,
        courses: new CourseModel(connection),
        enrollments: new EnrollmentModel(connection),
        payments: new PaymentModel(connection),
        auditLogs: new AuditLogModel(connection)
    });

    const app = express();
    app.use(express.json());
    app.use(createRoutes({
        checkoutController: new CheckoutController(checkoutService),
        reportController: new ReportController(new FinancialReportModel(connection)),
        userController: new UserController(users)
    }));
    app.use(errorHandler);
    return app;
}

async function start({ port, databasePath }) {
    const connection = new Connection(databasePath);
    await createSchema(connection);
    await seedDatabase(connection);

    createApp(connection).listen(port, () => {
        console.log(`Frankenstein LMS rodando na porta ${port}...`);
    });
}

if (require.main === module) {
    start(loadSettings()).catch((error) => {
        console.error('Falha ao iniciar a aplicação:', error);
        process.exit(1);
    });
}

module.exports = { createApp };
