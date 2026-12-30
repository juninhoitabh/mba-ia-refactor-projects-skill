function toReportEntry(course) {
    return {
        course: course.title,
        revenue: course.revenue,
        students: course.students.map(({ name, paid }) => ({ student: name, paid }))
    };
}

class ReportController {
    constructor(financialReports) {
        this.financialReports = financialReports;
    }

    showFinancial = async (req, res) => {
        const courses = await this.financialReports.summarizeByCourse();
        res.json(courses.map(toReportEntry));
    };
}

module.exports = ReportController;
