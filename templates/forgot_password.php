<?php
$con = mysqli_connect("localhost", "root", "Lleekkhh08&", "users");
$msg = "";

if (isset($_POST['submit'])) {
    $email = $_POST['email'];

    $check = mysqli_query($con, "SELECT * FROM users WHERE email='$email'");
    if (mysqli_num_rows($check) == 1) {
        header("Location: reset_password.php?email=$email");
        exit();
    } else {
        $msg = "Email not registered";
    }
}
?>

<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Forgot Password | Bizlytics</title>
    <link rel="stylesheet" href="../static/style.css">
</head>
<body>

<header>
    <img src="Gemini_Generated_Image_ew82qgew82qgew82-removebg-preview.png" alt="Website Image">
</header>

<main>
 <div class="login-container">
    <h2>Forgot Password</h2>
    <p>Enter your registered email</p>

    <form method="POST">
        <div class="input-group">
            <input type="email" name="email" placeholder="Email" required>
        </div>

        <button class="button-86" name="submit">Continue</button>
    </form>

    <p style="color:red;"><?php echo $msg; ?></p>

    <div class="extra-links">
        <a href="login.php">Back to Login Page</a>
    </div>
 </div>
</main>

<footer>
    <p>© 2025 Bizlytics — All Rights Reserved</p>
</footer>

</body>
</html>
