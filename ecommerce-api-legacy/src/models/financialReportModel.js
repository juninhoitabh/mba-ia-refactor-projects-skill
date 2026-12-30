const { PaymentStatus } = require('./paymentModel');

const UNKNOWN_STUDENT = 'Unknown';

const REPORT_QUERY = `
    SELECT c.id AS course_id, c.title,
           e.id AS enrollment_id,
           u.id AS user_id, u.name AS student_name,
           p.id AS payment_id, p.amount, p.status
    FROM courses c
    LEFT JOIN enrollments e ON e.course_id = c.id
    LEFT JOIN users u ON u.id = e.user_id
    LEFT JOIN payments p ON p.enrollment_id = e.id
    ORDER BY c.id, e.id
`;

class FinancialReportModel {
    constructor(connection) {
        this.connection = connection;
    }

    async summarizeByCourse() {
        const rows = await this.connection.transaction(() => this.connection.all(REPORT_QUERY));
        const courses = new Map();

        for (const row of rows) {
            if (!courses.has(row.course_id)) {
                courses.set(row.course_id, { title: row.title, revenue: 0, students: [] });
            }
            if (row.enrollment_id === null) continue;

            const course = courses.get(row.course_id);
            if (row.status === PaymentStatus.PAID) course.revenue += row.amount;
            course.students.push({
                name: row.user_id === null ? UNKNOWN_STUDENT : row.student_name,
                paid: row.payment_id === null ? 0 : row.amount
            });
        }

        return [...courses.values()];
    }
}

module.exports = FinancialReportModel;
