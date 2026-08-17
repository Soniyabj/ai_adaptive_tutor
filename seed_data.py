"""
Seed data: subjects, topics, question bank, and demo student.
"""
from backend.database import get_session, init_db
from backend.models import Subject, Topic, Question, User
from backend.auth import hash_password


import logging

logger = logging.getLogger(__name__)


def seed_all():
    """Run all seed operations."""
    init_db()
    db = get_session()
    try:
        _seed_subjects(db)
        _seed_topics(db)
        _seed_questions(db)
        _seed_demo_user(db)
        db.commit()
        logger.info("Database seeded successfully!")
    except Exception as e:
        db.rollback()
        logger.error(f"Seeding error: {e}")
    finally:
        db.close()


def _seed_subjects(db):
    """Seed subjects."""
    existing = db.query(Subject).first()
    if existing:
        logger.info("Subjects already seeded.")
        return

    ml = Subject(
        name="Machine Learning",
        description="Fundamentals of Machine Learning including supervised, unsupervised learning, and evaluation techniques."
    )
    db.add(ml)
    db.flush()
    logger.info("Subjects seeded.")


def _seed_topics(db):
    """Seed topics for Machine Learning."""
    existing = db.query(Topic).first()
    if existing:
        logger.info("Topics already seeded.")
        return

    ml = db.query(Subject).filter(Subject.name == "Machine Learning").first()
    if not ml:
        return

    topics = [
        ("Linear Regression", "Predicting continuous values using linear relationships between features."),
        ("Logistic Regression", "Classification algorithm using the logistic/sigmoid function for binary outcomes."),
        ("Decision Trees", "Tree-based models that make decisions through a series of feature-based splits."),
        ("Random Forest", "Ensemble method combining multiple decision trees using bagging for improved prediction."),
        ("SVM", "Support Vector Machines find optimal hyperplanes to separate classes with maximum margin."),
        ("K-Means Clustering", "Unsupervised algorithm that partitions data into K clusters based on distance to centroids."),
        ("Cross Validation", "Techniques for evaluating model performance by splitting data into training and validation sets."),
        ("Bias-Variance", "Understanding the tradeoff between model complexity (variance) and simplicity (bias)."),
        ("Overfitting", "When a model learns noise in training data, performing well on training but poorly on test data."),
        ("Underfitting", "When a model is too simple to capture the underlying patterns in the data."),
    ]

    for name, desc in topics:
        db.add(Topic(subject_id=ml.id, name=name, description=desc))

    db.flush()
    logger.info("Topics seeded.")


def _seed_questions(db):
    """Seed question bank with original ML questions."""
    existing = db.query(Question).first()
    if existing:
        logger.info("Questions already seeded.")
        return

    ml = db.query(Subject).filter(Subject.name == "Machine Learning").first()
    if not ml:
        return

    topics = {t.name: t.id for t in db.query(Topic).filter(Topic.subject_id == ml.id).all()}

    questions = _get_question_bank(ml.id, topics)

    for q in questions:
        db.add(Question(**q))

    db.flush()
    logger.info(f"{len(questions)} questions seeded.")


def _seed_demo_user(db):
    """Create a demo student account."""
    existing = db.query(User).filter(User.email == "demo@student.com").first()
    if existing:
        logger.info("Demo user already exists.")
        return

    demo = User(
        name="Alex Demo",
        email="demo@student.com",
        password_hash=hash_password("demo123"),
        course="Computer Science",
        semester="6th"
    )
    db.add(demo)
    db.flush()
    logger.info("Demo user created. Email: demo@student.com | Password: demo123")


def _get_question_bank(subject_id, topics):
    """Return the complete question bank."""
    qs = []

    # ===================== LINEAR REGRESSION =====================
    tid = topics.get("Linear Regression")
    if tid:
        qs.extend([
            {
                "subject_id": subject_id, "topic_id": tid,
                "question_text": "What does Linear Regression predict?",
                "option_a": "Categories", "option_b": "Continuous numerical values",
                "option_c": "Clusters", "option_d": "Rankings",
                "correct_answer": "B", "difficulty": "easy",
                "explanation": "Linear Regression predicts continuous numerical values by fitting a linear equation to the data.",
                "source": "bank"
            },
            {
                "subject_id": subject_id, "topic_id": tid,
                "question_text": "In the equation y = mx + b, what does 'b' represent?",
                "option_a": "Slope", "option_b": "Feature value",
                "option_c": "Y-intercept", "option_d": "Error term",
                "correct_answer": "C", "difficulty": "easy",
                "explanation": "In y = mx + b, 'b' is the y-intercept — the value of y when x is 0.",
                "source": "bank"
            },
            {
                "subject_id": subject_id, "topic_id": tid,
                "question_text": "Which loss function is most commonly used in Linear Regression?",
                "option_a": "Cross-entropy loss", "option_b": "Hinge loss",
                "option_c": "Mean Squared Error", "option_d": "Log loss",
                "correct_answer": "C", "difficulty": "medium",
                "explanation": "MSE (Mean Squared Error) is the standard loss function for Linear Regression.",
                "source": "bank"
            },
            {
                "subject_id": subject_id, "topic_id": tid,
                "question_text": "What assumption does Linear Regression make about the relationship between features and target?",
                "option_a": "Non-linear relationship", "option_b": "Linear relationship",
                "option_c": "Exponential relationship", "option_d": "No relationship required",
                "correct_answer": "B", "difficulty": "medium",
                "explanation": "Linear Regression assumes a linear relationship between input features and the target variable.",
                "source": "bank"
            },
            {
                "subject_id": subject_id, "topic_id": tid,
                "question_text": "If R² = 0.95, what does this indicate?",
                "option_a": "The model explains 95% of variance in the target", "option_b": "The model has 95% accuracy",
                "option_c": "95% of data points are correctly predicted", "option_d": "The error rate is 5%",
                "correct_answer": "A", "difficulty": "hard",
                "explanation": "R² measures the proportion of variance in the dependent variable explained by the model.",
                "source": "bank"
            },
        ])

    # ===================== LOGISTIC REGRESSION =====================
    tid = topics.get("Logistic Regression")
    if tid:
        qs.extend([
            {
                "subject_id": subject_id, "topic_id": tid,
                "question_text": "What type of problem does Logistic Regression solve?",
                "option_a": "Regression", "option_b": "Classification",
                "option_c": "Clustering", "option_d": "Dimensionality Reduction",
                "correct_answer": "B", "difficulty": "easy",
                "explanation": "Despite its name, Logistic Regression is used for classification problems.",
                "source": "bank"
            },
            {
                "subject_id": subject_id, "topic_id": tid,
                "question_text": "What function does Logistic Regression use to map outputs to probabilities?",
                "option_a": "ReLU", "option_b": "Softmax",
                "option_c": "Sigmoid", "option_d": "Tanh",
                "correct_answer": "C", "difficulty": "easy",
                "explanation": "The sigmoid function maps any real number to a value between 0 and 1.",
                "source": "bank"
            },
            {
                "subject_id": subject_id, "topic_id": tid,
                "question_text": "What is the range of the sigmoid function output?",
                "option_a": "-1 to 1", "option_b": "0 to 1",
                "option_c": "0 to infinity", "option_d": "-infinity to infinity",
                "correct_answer": "B", "difficulty": "medium",
                "explanation": "The sigmoid function σ(x) = 1/(1+e^(-x)) outputs values between 0 and 1.",
                "source": "bank"
            },
            {
                "subject_id": subject_id, "topic_id": tid,
                "question_text": "Which loss function is used in Logistic Regression?",
                "option_a": "Mean Squared Error", "option_b": "Binary Cross-Entropy",
                "option_c": "Huber Loss", "option_d": "Mean Absolute Error",
                "correct_answer": "B", "difficulty": "medium",
                "explanation": "Binary Cross-Entropy (log loss) penalizes confident but wrong predictions.",
                "source": "bank"
            },
            {
                "subject_id": subject_id, "topic_id": tid,
                "question_text": "In Logistic Regression, if the output probability is 0.7 and threshold is 0.5, the prediction is:",
                "option_a": "Class 0", "option_b": "Class 1",
                "option_c": "Uncertain", "option_d": "Depends on the loss function",
                "correct_answer": "B", "difficulty": "medium",
                "explanation": "Since 0.7 > 0.5 threshold, the model predicts the positive class (Class 1).",
                "source": "bank"
            },
        ])

    # ===================== DECISION TREES =====================
    tid = topics.get("Decision Trees")
    if tid:
        qs.extend([
            {
                "subject_id": subject_id, "topic_id": tid,
                "question_text": "What is a leaf node in a Decision Tree?",
                "option_a": "A node that splits data", "option_b": "The root of the tree",
                "option_c": "A terminal node with the final prediction", "option_d": "A node with the most data",
                "correct_answer": "C", "difficulty": "easy",
                "explanation": "A leaf node is a terminal node that provides the final classification or prediction.",
                "source": "bank"
            },
            {
                "subject_id": subject_id, "topic_id": tid,
                "question_text": "Which criterion is commonly used to split nodes in a classification tree?",
                "option_a": "Mean Squared Error", "option_b": "Gini Impurity",
                "option_c": "R-squared", "option_d": "Euclidean Distance",
                "correct_answer": "B", "difficulty": "medium",
                "explanation": "Gini Impurity measures how often a randomly chosen element would be incorrectly classified.",
                "source": "bank"
            },
            {
                "subject_id": subject_id, "topic_id": tid,
                "question_text": "What happens when a Decision Tree is allowed to grow very deep without limits?",
                "option_a": "Underfitting", "option_b": "Overfitting",
                "option_c": "Better generalization", "option_d": "Faster training",
                "correct_answer": "B", "difficulty": "medium",
                "explanation": "An unrestricted deep tree memorizes training data, leading to overfitting.",
                "source": "bank"
            },
            {
                "subject_id": subject_id, "topic_id": tid,
                "question_text": "What is Information Gain used for in Decision Trees?",
                "option_a": "Measuring model accuracy", "option_b": "Selecting the best feature to split on",
                "option_c": "Pruning the tree", "option_d": "Calculating the learning rate",
                "correct_answer": "B", "difficulty": "hard",
                "explanation": "Information Gain measures the reduction in entropy after a split, helping choose the best feature.",
                "source": "bank"
            },
            {
                "subject_id": subject_id, "topic_id": tid,
                "question_text": "What is pruning in the context of Decision Trees?",
                "option_a": "Adding more branches to the tree", "option_b": "Removing branches to reduce overfitting",
                "option_c": "Changing the root node", "option_d": "Normalizing the input features",
                "correct_answer": "B", "difficulty": "medium",
                "explanation": "Pruning removes branches that have little importance, helping reduce overfitting.",
                "source": "bank"
            },
        ])

    # ===================== RANDOM FOREST =====================
    tid = topics.get("Random Forest")
    if tid:
        qs.extend([
            {
                "subject_id": subject_id, "topic_id": tid,
                "question_text": "Random Forest is an example of which type of learning?",
                "option_a": "Single model learning", "option_b": "Ensemble learning",
                "option_c": "Unsupervised learning", "option_d": "Reinforcement learning",
                "correct_answer": "B", "difficulty": "easy",
                "explanation": "Random Forest is an ensemble method that combines multiple decision trees.",
                "source": "bank"
            },
            {
                "subject_id": subject_id, "topic_id": tid,
                "question_text": "What technique does Random Forest use to create diverse trees?",
                "option_a": "Boosting", "option_b": "Bagging (Bootstrap Aggregating)",
                "option_c": "Stacking", "option_d": "Gradient descent",
                "correct_answer": "B", "difficulty": "medium",
                "explanation": "Random Forest uses Bagging — each tree is trained on a random subset of the data with replacement.",
                "source": "bank"
            },
            {
                "subject_id": subject_id, "topic_id": tid,
                "question_text": "How does Random Forest combine predictions from multiple trees for classification?",
                "option_a": "Takes the average prediction", "option_b": "Uses majority voting",
                "option_c": "Takes the maximum prediction", "option_d": "Uses gradient combination",
                "correct_answer": "B", "difficulty": "medium",
                "explanation": "For classification, Random Forest uses majority voting across all trees.",
                "source": "bank"
            },
            {
                "subject_id": subject_id, "topic_id": tid,
                "question_text": "Why does Random Forest randomly select a subset of features at each split?",
                "option_a": "To speed up training", "option_b": "To reduce correlation between trees",
                "option_c": "To increase the depth of trees", "option_d": "To reduce the number of trees needed",
                "correct_answer": "B", "difficulty": "hard",
                "explanation": "Random feature selection decorrelates trees, making the ensemble more robust.",
                "source": "bank"
            },
            {
                "subject_id": subject_id, "topic_id": tid,
                "question_text": "Compared to a single Decision Tree, Random Forest generally has:",
                "option_a": "Higher variance", "option_b": "Higher bias",
                "option_c": "Lower variance and better generalization", "option_d": "Faster training time",
                "correct_answer": "C", "difficulty": "medium",
                "explanation": "Averaging predictions from multiple trees reduces variance and improves generalization.",
                "source": "bank"
            },
        ])

    # ===================== SVM =====================
    tid = topics.get("SVM")
    if tid:
        qs.extend([
            {
                "subject_id": subject_id, "topic_id": tid,
                "question_text": "What does SVM stand for?",
                "option_a": "Simple Vector Machine", "option_b": "Support Vector Machine",
                "option_c": "Supervised Vector Method", "option_d": "Standard Variance Model",
                "correct_answer": "B", "difficulty": "easy",
                "explanation": "SVM stands for Support Vector Machine.",
                "source": "bank"
            },
            {
                "subject_id": subject_id, "topic_id": tid,
                "question_text": "What does SVM try to maximize?",
                "option_a": "The number of support vectors", "option_b": "The margin between classes",
                "option_c": "The training accuracy", "option_d": "The number of features",
                "correct_answer": "B", "difficulty": "medium",
                "explanation": "SVM finds the hyperplane that maximizes the margin between the closest points of different classes.",
                "source": "bank"
            },
            {
                "subject_id": subject_id, "topic_id": tid,
                "question_text": "What are support vectors?",
                "option_a": "All training data points", "option_b": "Data points farthest from the decision boundary",
                "option_c": "Data points closest to the decision boundary", "option_d": "Outlier points",
                "correct_answer": "C", "difficulty": "medium",
                "explanation": "Support vectors are the data points closest to the decision boundary that define the margin.",
                "source": "bank"
            },
            {
                "subject_id": subject_id, "topic_id": tid,
                "question_text": "What is the kernel trick in SVM?",
                "option_a": "A method to reduce training time", "option_b": "A technique to handle non-linearly separable data by mapping to higher dimensions",
                "option_c": "A data augmentation technique", "option_d": "A regularization method",
                "correct_answer": "B", "difficulty": "hard",
                "explanation": "The kernel trick implicitly maps data to a higher-dimensional space where it becomes linearly separable.",
                "source": "bank"
            },
            {
                "subject_id": subject_id, "topic_id": tid,
                "question_text": "Which kernel is equivalent to standard linear SVM?",
                "option_a": "Polynomial kernel", "option_b": "RBF kernel",
                "option_c": "Linear kernel", "option_d": "Sigmoid kernel",
                "correct_answer": "C", "difficulty": "medium",
                "explanation": "The linear kernel K(x,y) = x·y is equivalent to standard linear SVM without transformation.",
                "source": "bank"
            },
        ])

    # ===================== K-MEANS CLUSTERING =====================
    tid = topics.get("K-Means Clustering")
    if tid:
        qs.extend([
            {
                "subject_id": subject_id, "topic_id": tid,
                "question_text": "K-Means is what type of learning algorithm?",
                "option_a": "Supervised", "option_b": "Unsupervised",
                "option_c": "Semi-supervised", "option_d": "Reinforcement",
                "correct_answer": "B", "difficulty": "easy",
                "explanation": "K-Means is an unsupervised learning algorithm — it does not use labeled data.",
                "source": "bank"
            },
            {
                "subject_id": subject_id, "topic_id": tid,
                "question_text": "What does 'K' represent in K-Means?",
                "option_a": "Number of features", "option_b": "Number of clusters",
                "option_c": "Number of iterations", "option_d": "Number of data points",
                "correct_answer": "B", "difficulty": "easy",
                "explanation": "K is the number of clusters the algorithm will partition the data into.",
                "source": "bank"
            },
            {
                "subject_id": subject_id, "topic_id": tid,
                "question_text": "How are data points assigned to clusters in K-Means?",
                "option_a": "Based on the farthest centroid", "option_b": "Based on the nearest centroid",
                "option_c": "Randomly each iteration", "option_d": "Based on feature importance",
                "correct_answer": "B", "difficulty": "medium",
                "explanation": "Each data point is assigned to the cluster whose centroid is closest to it.",
                "source": "bank"
            },
            {
                "subject_id": subject_id, "topic_id": tid,
                "question_text": "What is the Elbow Method used for in K-Means?",
                "option_a": "To initialize centroids", "option_b": "To determine the optimal number of clusters",
                "option_c": "To measure accuracy", "option_d": "To handle outliers",
                "correct_answer": "B", "difficulty": "medium",
                "explanation": "The Elbow Method plots inertia vs K to find the point where increasing K gives diminishing returns.",
                "source": "bank"
            },
            {
                "subject_id": subject_id, "topic_id": tid,
                "question_text": "A major limitation of K-Means is that it:",
                "option_a": "Cannot handle large datasets", "option_b": "Requires the number of clusters to be specified beforehand",
                "option_c": "Only works with categorical data", "option_d": "Cannot converge",
                "correct_answer": "B", "difficulty": "medium",
                "explanation": "K-Means requires K to be specified before training, which can be challenging.",
                "source": "bank"
            },
        ])

    # ===================== CROSS VALIDATION =====================
    tid = topics.get("Cross Validation")
    if tid:
        qs.extend([
            {
                "subject_id": subject_id, "topic_id": tid,
                "question_text": "What is the main purpose of Cross Validation?",
                "option_a": "To increase training data", "option_b": "To evaluate model performance on unseen data",
                "option_c": "To speed up training", "option_d": "To select features",
                "correct_answer": "B", "difficulty": "easy",
                "explanation": "Cross Validation evaluates how well a model generalizes to independent datasets.",
                "source": "bank"
            },
            {
                "subject_id": subject_id, "topic_id": tid,
                "question_text": "In 5-fold Cross Validation, how many times is the model trained?",
                "option_a": "1 time", "option_b": "5 times",
                "option_c": "10 times", "option_d": "It depends on the data size",
                "correct_answer": "B", "difficulty": "easy",
                "explanation": "In 5-fold CV, the data is split into 5 folds, and the model is trained 5 times, each time with a different fold as the test set.",
                "source": "bank"
            },
            {
                "subject_id": subject_id, "topic_id": tid,
                "question_text": "What is Leave-One-Out Cross Validation (LOOCV)?",
                "option_a": "Using 90% data for training", "option_b": "Each sample is used as a test set once",
                "option_c": "Leaving out one feature", "option_d": "Removing outliers before validation",
                "correct_answer": "B", "difficulty": "hard",
                "explanation": "In LOOCV, each data point is used as a single test sample, and the rest as training data.",
                "source": "bank"
            },
            {
                "subject_id": subject_id, "topic_id": tid,
                "question_text": "Why is Cross Validation preferred over a single train-test split?",
                "option_a": "It is faster", "option_b": "It gives a more reliable estimate of model performance",
                "option_c": "It works only for linear models", "option_d": "It eliminates the need for a test set entirely",
                "correct_answer": "B", "difficulty": "medium",
                "explanation": "Cross Validation uses all data for both training and testing across folds, giving more robust performance estimates.",
                "source": "bank"
            },
        ])

    # ===================== BIAS-VARIANCE =====================
    tid = topics.get("Bias-Variance")
    if tid:
        qs.extend([
            {
                "subject_id": subject_id, "topic_id": tid,
                "question_text": "What is bias in machine learning?",
                "option_a": "Error from random noise", "option_b": "Error from oversimplifying assumptions in the model",
                "option_c": "Error from too many features", "option_d": "Error from insufficient data",
                "correct_answer": "B", "difficulty": "easy",
                "explanation": "Bias is the error from oversimplified assumptions, causing models to miss relevant patterns.",
                "source": "bank"
            },
            {
                "subject_id": subject_id, "topic_id": tid,
                "question_text": "A model with high variance and low bias most likely has which problem?",
                "option_a": "Underfitting", "option_b": "Overfitting",
                "option_c": "Good generalization", "option_d": "Data leakage",
                "correct_answer": "B", "difficulty": "medium",
                "explanation": "High variance means the model is too sensitive to training data, a sign of overfitting.",
                "source": "bank"
            },
            {
                "subject_id": subject_id, "topic_id": tid,
                "question_text": "The total error of a model can be decomposed into:",
                "option_a": "Bias + Variance + Irreducible Error", "option_b": "Training Error + Test Error",
                "option_c": "Precision + Recall", "option_d": "Accuracy + Loss",
                "correct_answer": "A", "difficulty": "hard",
                "explanation": "Total Error = Bias² + Variance + Irreducible Error (noise in the data).",
                "source": "bank"
            },
            {
                "subject_id": subject_id, "topic_id": tid,
                "question_text": "Increasing model complexity generally causes:",
                "option_a": "Bias increases, variance decreases", "option_b": "Bias decreases, variance increases",
                "option_c": "Both increase", "option_d": "Both decrease",
                "correct_answer": "B", "difficulty": "medium",
                "explanation": "More complex models fit training data better (lower bias) but are more sensitive to data changes (higher variance).",
                "source": "bank"
            },
        ])

    # ===================== OVERFITTING =====================
    tid = topics.get("Overfitting")
    if tid:
        qs.extend([
            {
                "subject_id": subject_id, "topic_id": tid,
                "question_text": "Overfitting occurs when a model:",
                "option_a": "Performs poorly on both training and test data", "option_b": "Performs well on training data but poorly on test data",
                "option_c": "Performs well on both datasets", "option_d": "Cannot be trained",
                "correct_answer": "B", "difficulty": "easy",
                "explanation": "Overfitting means the model memorizes training data but fails to generalize to new data.",
                "source": "bank"
            },
            {
                "subject_id": subject_id, "topic_id": tid,
                "question_text": "Which technique helps prevent overfitting?",
                "option_a": "Increasing model complexity", "option_b": "Regularization",
                "option_c": "Using more features", "option_d": "Training for more epochs without validation",
                "correct_answer": "B", "difficulty": "medium",
                "explanation": "Regularization (L1, L2) adds a penalty for model complexity, discouraging overfitting.",
                "source": "bank"
            },
            {
                "subject_id": subject_id, "topic_id": tid,
                "question_text": "A model shows 99% training accuracy but 55% test accuracy. This is most likely:",
                "option_a": "Underfitting", "option_b": "Overfitting",
                "option_c": "Good performance", "option_d": "Random prediction",
                "correct_answer": "B", "difficulty": "easy",
                "explanation": "A large gap between training and test performance is a clear sign of overfitting.",
                "source": "bank"
            },
            {
                "subject_id": subject_id, "topic_id": tid,
                "question_text": "Which of these is NOT a method to reduce overfitting?",
                "option_a": "Cross-validation", "option_b": "Collecting more training data",
                "option_c": "Removing regularization", "option_d": "Early stopping",
                "correct_answer": "C", "difficulty": "medium",
                "explanation": "Removing regularization makes overfitting worse, not better.",
                "source": "bank"
            },
            {
                "subject_id": subject_id, "topic_id": tid,
                "question_text": "Dropout is a regularization technique used primarily in:",
                "option_a": "Decision Trees", "option_b": "Neural Networks",
                "option_c": "K-Means", "option_d": "Linear Regression",
                "correct_answer": "B", "difficulty": "hard",
                "explanation": "Dropout randomly deactivates neurons during training to prevent overfitting in neural networks.",
                "source": "bank"
            },
        ])

    # ===================== UNDERFITTING =====================
    tid = topics.get("Underfitting")
    if tid:
        qs.extend([
            {
                "subject_id": subject_id, "topic_id": tid,
                "question_text": "Underfitting occurs when:",
                "option_a": "The model is too complex", "option_b": "The model is too simple to capture patterns",
                "option_c": "There is too much training data", "option_d": "The model trains for too long",
                "correct_answer": "B", "difficulty": "easy",
                "explanation": "Underfitting happens when the model is too simple to capture the underlying patterns in the data.",
                "source": "bank"
            },
            {
                "subject_id": subject_id, "topic_id": tid,
                "question_text": "A model with high bias and low variance is likely:",
                "option_a": "Overfitting", "option_b": "Underfitting",
                "option_c": "Performing optimally", "option_d": "Overly complex",
                "correct_answer": "B", "difficulty": "medium",
                "explanation": "High bias indicates the model makes strong simplifying assumptions, causing underfitting.",
                "source": "bank"
            },
            {
                "subject_id": subject_id, "topic_id": tid,
                "question_text": "How can underfitting be addressed?",
                "option_a": "Reduce the number of features", "option_b": "Add more features or use a more complex model",
                "option_c": "Add more regularization", "option_d": "Reduce training data",
                "correct_answer": "B", "difficulty": "medium",
                "explanation": "Adding features or increasing model complexity helps capture patterns that a simple model misses.",
                "source": "bank"
            },
            {
                "subject_id": subject_id, "topic_id": tid,
                "question_text": "Using a linear model for highly non-linear data would most likely result in:",
                "option_a": "Overfitting", "option_b": "Perfect predictions",
                "option_c": "Underfitting", "option_d": "Faster convergence",
                "correct_answer": "C", "difficulty": "medium",
                "explanation": "A linear model cannot capture non-linear relationships, resulting in underfitting.",
                "source": "bank"
            },
        ])

    return qs


if __name__ == "__main__":
    seed_all()
