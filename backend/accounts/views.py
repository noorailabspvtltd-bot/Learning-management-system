from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .utils import get_linked_student, get_linked_trainer, get_role


class MeView(APIView):
    """Return the logged-in user and their role.

    The frontend calls this after login to decide which portal to open.
    ``role`` is ``None`` for a user without a role group.
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        student = get_linked_student(user)
        trainer = get_linked_trainer(user)
        return Response(
            {
                "id": user.id,
                "username": user.get_username(),
                "first_name": user.first_name,
                "last_name": user.last_name,
                "role": get_role(user),
                "student_id": student.id if student else None,
                "trainer_id": trainer.id if trainer else None,
            }
        )
